package com.on.ebx.highered;

import java.io.ByteArrayOutputStream;
import java.io.IOException;
import java.io.InputStream;
import java.io.OutputStream;
import java.net.HttpURLConnection;
import java.net.URL;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.file.Paths;
import java.nio.file.StandardCopyOption;
import java.util.ArrayList;
import java.util.Base64;
import java.util.List;
import java.util.Set;
import java.util.logging.Level;
import java.util.logging.Logger;

import jakarta.servlet.ServletContext;
import jakarta.servlet.ServletContextEvent;
import jakarta.servlet.ServletContextListener;
import jakarta.servlet.annotation.WebListener;

/**
 * Installs the Higher Ed People 360 accelerator when the module starts, so that deploying the WAR is the whole install.
 *
 * <p>It is off unless three settings are given (environment variables, JVM system properties, or the file
 * {@code <catalina.base>/conf/ebx-higher-ed.properties}):
 * {@code HIGHERED_INSTALL_URL} (the server's own address, e.g. {@code http://localhost:8080}), {@code HIGHERED_INSTALL_USER}
 * and {@code HIGHERED_INSTALL_PASSWORD} (an administrator). It then waits for EBX to answer and runs, in order (each step
 * needs the previous one; see AGENTS.md, "Install order on a fresh server"):</p>
 * <ol>
 * <li>the Selection Studio workflow roles in the directory (upsert);</li>
 * <li>when the {@code HigherEdMastering} dataspace does not exist yet, the two packaged staging archives
 * {@code WEB-INF/staging/ebx.higher.ed.core.zip} (dataspaces, data models, publications, datasets with their data, profiles
 * and permissions) then {@code ebx.higher.ed.app.zip} (staging model, workflows, perspectives, views, DAM). The mastering
 * model's publication ships without its trigger scripts: they name the model itself and cannot compile before it exists;
 * the scripts are declared in the model and are published in step 4;</li>
 * <li>Match and Merge: {@code WEB-INF/staging/matching/<Table>.json} through EBX's Match and Merge MCP endpoint. The three
 * member tables take apply_matching_config; Person, the business object's main table, is built with the business-object
 * tools (merge policy, then policies, trusted sources, settings) and the business object is activated. A table that already
 * has a configuration is left alone. Survivorship ships disabled;</li>
 * <li>the mastering model is published again through the data-model MCP endpoint, which compiles its trigger scripts;</li>
 * <li>the Layout Designer forms, explorers and home pages, the toolbox workflow launchers and the org chart (DMDV)
 * configuration (upsert by key);</li>
 * <li>menu icons, and the DAM files of the two drives, copied from {@code WEB-INF/assets} into {@code HIGHERED_ASSETS_DIR}
 * (the folder that holds the drive folders); skipped when it is not set;</li>
 * <li>when ebx-privacy is on the server with the US higher education regulations: the domain HIGHER_ED_PEOPLE, its personal
 * fields, the FERPA directory information purpose and the opt-outs already recorded on Person (see
 * {@link PrivacyRegistration}); skipped otherwise.</li>
 * </ol>
 * <p>The AI Assistant functions are not installed: each server names its own language models. They are packaged in
 * {@code WEB-INF/staging/config/ai_functions.json} and described in docs/INSTALL.md.</p>
 * <p>Every step is idempotent: a restart re-applies the configuration rows and leaves data and matching alone. Optional:
 * {@code HIGHERED_INSTALL_FORCE=true} imports the archives over an existing installation; {@code HIGHERED_FORCE_MATCHING=true}
 * replaces existing Match and Merge configurations (their exclusion decisions are lost); {@code HIGHERED_MATCH_MCP} names the
 * Match and Merge MCP server when it is neither {@code match-merge-admin} nor {@code match-merge}; {@code HIGHERED_MODEL_MCP}
 * names the data-model MCP server when it is not {@code data-model}.</p>
 * <p>Each step logs a line starting with {@code ebx-higher-ed:}; the last one says whether everything succeeded.</p>
 */
@WebListener
public class HigherEdAutoInstaller implements ServletContextListener
{
	private static final Logger LOG = Logger.getLogger("ebx-higher-ed");
	private static final String STAGING = "/ebx-dataservices/rest/staging/v1";
	private static final String DATA = "/ebx-dataservices/rest/data/v1";
	private static final String MCP = "/ebx-assistant/mcp/v1/";
	private static final String MODEL = "urn:ebx:publication:HigherEdPeople360";
	private static final String PUBLICATION = "HigherEdPeople360";
	/** Member tables of the Person business object, configured with apply_matching_config. */
	private static final String[] MEMBER_TABLES = { "PersonAddress", "PersonContactPoint", "PersonIdentifier" };
	private static final String[] ARCHIVES = { "ebx.higher.ed.core", "ebx.higher.ed.app" };
	private static final String DMDV = "Bebx-addon-dmdv-configuration/ebx-addon-dmdv-configuration/root/dataConfiguration/";
	private static final String[] PERSPECTIVES = { "HigherEdPeople360", "HigherEdPeople360CSU", "HigherEdPeople360All" };
	private static final String[] ROLES = { "HigherEdReviewer", "HigherEdChair", "HigherEdSelectionStaff" };

	@Override
	public void contextInitialized(final ServletContextEvent event)
	{
		final String base = setting("HIGHERED_INSTALL_URL");
		final String user = setting("HIGHERED_INSTALL_USER");
		final String password = setting("HIGHERED_INSTALL_PASSWORD");
		if (base == null || user == null || password == null)
		{
			LOG.info("ebx-higher-ed: automatic install is off (set HIGHERED_INSTALL_URL, HIGHERED_INSTALL_USER and HIGHERED_INSTALL_PASSWORD, or put them in conf/ebx-higher-ed.properties, to turn it on).");
			return;
		}
		final ServletContext context = event.getServletContext();
		final Installer installer = new Installer(context, base.replaceAll("/+$", ""),
			"Basic " + Base64.getEncoder().encodeToString((user + ":" + password).getBytes(StandardCharsets.UTF_8)));
		final Thread worker = new Thread(installer::run, "ebx-higher-ed-installer");
		worker.setDaemon(true);
		worker.start();
	}

	/**
	 * A setting: environment variable, else JVM system property, else the file {@code <catalina.base>/conf/ebx-higher-ed.properties}
	 * (read at each start, so a WAR deployed while Tomcat runs installs without a restart; remove the password from it
	 * once installed).
	 */
	static String setting(final String name)
	{
		String value = System.getenv(name);
		if (value == null || value.isEmpty())
		{
			value = System.getProperty(name);
		}
		if (value == null || value.isEmpty())
		{
			value = HigherEdAutoInstaller.fileSettings().getProperty(name);
		}
		return value == null || value.trim().isEmpty() ? null : value.trim();
	}

	static java.util.Properties fileSettings()
	{
		final java.util.Properties p = new java.util.Properties();
		final String base = System.getProperty("catalina.base");
		if (base != null)
		{
			final Path file = Paths.get(base, "conf", "ebx-higher-ed.properties");
			if (Files.isRegularFile(file))
			{
				try (InputStream in = Files.newInputStream(file))
				{
					p.load(in);
				}
				catch (final IOException e)
				{
					LOG.warning("ebx-higher-ed: cannot read " + file + ": " + e.getMessage());
				}
			}
		}
		return p;
	}

	static boolean flag(final String name)
	{
		return "true".equalsIgnoreCase(setting(name));
	}

	/** One install run. Package-visible for tests. */
	static final class Installer
	{
		private final ServletContext context;
		private final String base;
		private final String auth;
		private String mcpServer;
		private final List<String> failures = new ArrayList<String>();

		Installer(final ServletContext pContext, final String pBase, final String pAuth)
		{
			this.context = pContext;
			this.base = pBase;
			this.auth = pAuth;
		}

		void run()
		{
			try
			{
				if (!this.waitForEbx())
				{
					LOG.warning("ebx-higher-ed: EBX did not answer within 10 minutes; automatic install skipped.");
					return;
				}
				this.roles();
				if (!this.archive())
				{
					LOG.warning("ebx-higher-ed: install stopped: the staging archive was not imported (see above).");
					return;
				}
				final boolean matched = this.matching();
				if (matched)
				{
					this.republish();
				}
				else
				{
					this.failures.add("mastering model not republished: Match and Merge is incomplete, so the trigger scripts that read its fields cannot compile yet");
				}
				this.rows("forms.json", "BLayoutDesigner/LayoutDesigner/root/FormLayout");
				this.rows("explorers.json", "BLayoutDesigner/LayoutDesigner/root/ExplorerLayout");
				this.rows("homepages.json", "BLayoutDesigner/LayoutDesigner/root/HomePage");
				this.rows("launchers.json", "BTechnicalConfiguration/TechnicalConfiguration/root/WorkflowLauncher");
				this.rows("dmdv_configuration.json", DMDV + "configuration");
				this.rows("dmdv_tableConfiguration.json", DMDV + "tableConfiguration");
				this.rows("dmdv_linkConfiguration.json", DMDV + "linkConfiguration");
				this.icons();
				this.assets();
				this.privacy();
				if (this.failures.isEmpty())
				{
					LOG.info("ebx-higher-ed: installed. Open the perspective \"Higher Ed People 360\".");
				}
				else
				{
					LOG.warning("ebx-higher-ed: installed with " + this.failures.size() + " problem(s): " + String.join("; ", this.failures));
				}
			}
			catch (final Exception e)
			{
				LOG.log(Level.WARNING, "ebx-higher-ed: automatic install failed", e);
			}
		}

		private boolean waitForEbx() throws InterruptedException
		{
			for (int i = 0; i < 120; i++)
			{
				try
				{
					if (this.call("GET", STAGING + "/domains", null, null, "application/json").status == 200)
					{
						return true;
					}
				}
				catch (final IOException ignored)
				{
					// EBX is still starting
				}
				Thread.sleep(5000);
			}
			return false;
		}

		private void roles() throws IOException
		{
			final StringBuilder body = new StringBuilder("{\"rows\":[");
			for (int i = 0; i < ROLES.length; i++)
			{
				body.append(i == 0 ? "" : ",").append("{\"content\":{\"name\":{\"content\":\"").append(ROLES[i]).append("\"}}}");
			}
			body.append("]}");
			final Answer a = this.call("POST", DATA + "/Bebx-directory/ebx-directory/directory/roles?updateOrInsert=true", "application/json",
				body.toString().getBytes(StandardCharsets.UTF_8), "application/json");
			this.report("roles " + String.join(", ", ROLES), a);
		}

		/** True when the accelerator's data is there afterwards (imported now or already present). */
		private boolean archive() throws IOException
		{
			final boolean present = this.call("GET", DATA + "/BHigherEdMastering", null, null, "application/json").status == 200;
			if (present && !flag("HIGHERED_INSTALL_FORCE"))
			{
				LOG.info("ebx-higher-ed: staging archives: already installed (HigherEdMastering exists), not imported again.");
				return true;
			}
			// Prerequisite checked up front: the staging import has no dry run (dryRun=true imports for real).
			if (this.call("GET", DATA + "/BReferenceData/ReferenceDataHub", null, null, "application/json").status == 404)
			{
				LOG.warning("ebx-higher-ed: the Reference Data Hub dataset (ReferenceData/ReferenceDataHub) is missing: install ebx-reference-data 1.5 or later first, then restart. Higher Ed's country, state and language fields refer to it.");
			}
			final String query = "?asyncImport=false&importDefinition=true" + (flag("HIGHERED_INSTALL_FORCE") ? "&forceUpdateOnSameHash=true" : "");
			for (final String archive : ARCHIVES)
			{
				final byte[] zip = this.read("/WEB-INF/staging/" + archive + ".zip");
				if (zip == null)
				{
					this.failures.add("WEB-INF/staging/" + archive + ".zip is missing from the module");
					return false;
				}
				final Answer a = this.call("POST", STAGING + "/archives" + query, "application/octet-stream", zip, "application/json");
				final List<String> blocking = HigherEdAutoInstaller.blockingMessages(a.body);
				if (!a.ok() || HigherEdAutoInstaller.reportFailed(a.body))
				{
					this.failures.add("staging archive " + archive + ": HTTP " + a.status + " " + HigherEdAutoInstaller.reportStatus(a.body)
						+ (blocking.isEmpty() ? " " + a.shortBody() : ", failed items: " + String.join("; ", blocking)));
					return false;
				}
				LOG.info("ebx-higher-ed: staging archive " + archive + " imported (" + HigherEdAutoInstaller.reportStatus(a.body) + ")"
					+ (blocking.isEmpty() ? "." : "; items not imported: " + String.join("; ", blocking)));
			}
			return true;
		}

		/** True when Person's business object is configured (now or before). */
		private boolean matching() throws IOException
		{
			for (final String table : MEMBER_TABLES)
			{
				final byte[] config = this.read("/WEB-INF/staging/matching/" + table + ".json");
				if (config == null)
				{
					continue;
				}
				final String args = "{\"table\":\"/root/" + table + "\",\"dataModel\":\"" + MODEL + "\"";
				if (this.configured(args) && !flag("HIGHERED_FORCE_MATCHING"))
				{
					LOG.info("ebx-higher-ed: matching /root/" + table + ": already configured, kept.");
					continue;
				}
				final Answer applied = this.tool("apply_matching_config", args + ",\"config\":" + new String(config, StandardCharsets.UTF_8) + "}");
				this.toolReport("matching /root/" + table, applied);
			}
			return this.person();
		}

		/**
		 * Person is the main table of the Person business object: apply_matching_config refuses it. Its configuration is
		 * rebuilt from Person.json with the business-object tools, in the order they need: the merge policy, the policies
		 * without a merge policy, the policies that name one, trusted sources, table settings; then the business object is
		 * activated.
		 */
		private boolean person() throws IOException
		{
			final String bo = "\"dataModel\":\"" + MODEL + "\",\"businessObject\":\"/root/Person\"";
			final String target = "{" + bo + ",\"table\":\"/root/Person\"";
			if (this.configured(target + "}") && !flag("HIGHERED_FORCE_MATCHING"))
			{
				LOG.info("ebx-higher-ed: matching /root/Person: already configured, kept.");
				// Activation is idempotent and creates any missing companion metadataset (e.g. after a member table was
				// configured again), so it runs every time.
				return this.toolReport("Person business object activation", this.tool("activate_business_object_matching", "{" + bo + "}"));
			}
			final byte[] raw = this.read("/WEB-INF/staging/matching/Person.json");
			if (raw == null)
			{
				this.failures.add("WEB-INF/staging/matching/Person.json is missing from the module");
				return false;
			}
			final String config = new String(raw, StandardCharsets.UTF_8);
			boolean ok = true;
			for (final String merge : HigherEdAutoInstaller.arrayItems(config, "mergePolicies"))
			{
				ok &= this.toolReport("Person merge policy", this.tool("generate_merge_policy", target + ",\"mergePolicy\":" + merge + "}"));
			}
			final List<String> policies = HigherEdAutoInstaller.arrayItems(config, "matchingPolicies");
			for (final boolean withMerge : new boolean[] { false, true })
			{
				for (final String policy : policies)
				{
					if (HigherEdAutoInstaller.namesMergePolicy(policy) == withMerge)
					{
						ok &= this.toolReport("Person matching policy", this.tool("generate_matching_policy", target + ",\"matchingPolicy\":" + policy + "}"));
					}
				}
			}
			final String trusted = HigherEdAutoInstaller.objectItem(config, "trustedSources");
			if (trusted != null)
			{
				ok &= this.toolReport("Person trusted sources", this.tool("set_trusted_sources", "{\"dataModel\":\"" + MODEL + "\",\"table\":\"/root/Person\",\"trustedSources\":" + trusted + "}"));
			}
			final String settings = HigherEdAutoInstaller.objectItem(config, "tableSettings");
			if (settings != null)
			{
				ok &= this.toolReport("Person table settings", this.tool("set_table_settings", "{\"dataModel\":\"" + MODEL + "\",\"table\":\"/root/Person\",\"settings\":" + settings + "}"));
			}
			ok &= this.toolReport("Person business object activation", this.tool("activate_business_object_matching", "{" + bo + "}"));
			return ok;
		}

		private boolean configured(final String args) throws IOException
		{
			final Answer existing = this.tool("get_matching_config", args);
			return existing != null && existing.ok() && Answer.success(existing.body);
		}

		private boolean toolReport(final String what, final Answer a)
		{
			if (a != null && a.ok() && Answer.success(a.body))
			{
				LOG.info("ebx-higher-ed: " + what + ": applied.");
				return true;
			}
			this.failures.add(what + (a == null ? ": no Match and Merge MCP server" : ": " + a.shortBody()));
			return false;
		}

		/** Publishes the mastering model again, which compiles the trigger scripts declared in it. */
		private void republish() throws IOException
		{
			final String server = setting("HIGHERED_MODEL_MCP") != null ? setting("HIGHERED_MODEL_MCP") : "data-model";
			final String body = "{\"jsonrpc\":\"2.0\",\"id\":1,\"method\":\"tools/call\",\"params\":{\"name\":\"publish_data_model\",\"arguments\":{\"data_model_name\":\""
				+ PUBLICATION + "\",\"publication_name\":\"" + PUBLICATION + "\"}}}";
			final Answer a = this.call("POST", MCP + server, "application/json", body.getBytes(StandardCharsets.UTF_8), "application/json, text/event-stream");
			if (a.ok() && (a.body.contains("\\\"published\\\":true") || a.body.contains("\"published\":true")))
			{
				LOG.info("ebx-higher-ed: mastering model " + PUBLICATION + " republished with its trigger scripts.");
			}
			else
			{
				this.failures.add("republish of " + PUBLICATION + " (trigger scripts): " + a.shortBody());
			}
		}

		/** A Match and Merge MCP tool call; null when no server answers. */
		private Answer tool(final String name, final String arguments) throws IOException
		{
			final String server = this.mcpServer();
			if (server == null)
			{
				return null;
			}
			final String body = "{\"jsonrpc\":\"2.0\",\"id\":1,\"method\":\"tools/call\",\"params\":{\"name\":\"" + name + "\",\"arguments\":" + arguments + "}}";
			return this.call("POST", MCP + server, "application/json", body.getBytes(StandardCharsets.UTF_8), "application/json, text/event-stream");
		}

		private String mcpServer() throws IOException
		{
			if (this.mcpServer != null)
			{
				return this.mcpServer;
			}
			final String named = setting("HIGHERED_MATCH_MCP");
			for (final String candidate : named != null ? new String[] { named } : new String[] { "match-merge-admin", "match-merge" })
			{
				final Answer a = this.call("POST", MCP + candidate, "application/json",
					"{\"jsonrpc\":\"2.0\",\"id\":1,\"method\":\"tools/list\"}".getBytes(StandardCharsets.UTF_8), "application/json, text/event-stream");
				if (a.ok() && a.body.contains("\"result\"") && a.body.contains("apply_matching_config"))
				{
					this.mcpServer = candidate;
					return candidate;
				}
			}
			return null;
		}

		/** Upserts a packaged rows file (already in the data REST "rows" shape). */
		private void rows(final String file, final String table) throws IOException
		{
			final byte[] rows = this.read("/WEB-INF/staging/config/rest/" + file);
			if (rows == null)
			{
				LOG.info("ebx-higher-ed: " + file + ": not packaged, skipped.");
				return;
			}
			this.report(file, this.call("POST", DATA + "/" + table + "?updateOrInsert=true", "application/json", rows, "application/json"));
		}

		/**
		 * The perspectives were exported from a server where their menu icons were served by ebx-connectors; this module
		 * serves the same files under /ebx-higher-ed/www/people360/icons, so each icon address is pointed there.
		 */
		private void icons() throws IOException
		{
			final String from = "/ebx-connectors/www/common/people360/";
			final String to = "/ebx-higher-ed/www/people360/";
			for (final String perspective : PERSPECTIVES)
			{
				final String items = DATA + "/Bebx-manager/" + perspective + "/domain/menuItem";
				final Answer list = this.call("GET", items + "?pageSize=2000&includeLabel=no&includeSelector=false&includeDetails=false", null, null, "application/json");
				if (!list.ok())
				{
					this.failures.add("icons of " + perspective + ": HTTP " + list.status);
					continue;
				}
				int moved = 0;
				for (final String[] item : HigherEdAutoInstaller.iconsToMove(list.body, from))
				{
					final String body = "{\"content\":{\"icon\":{\"content\":{\"type\":{\"content\":\"url\"},\"reference\":{\"content\":\""
						+ item[1].replace(from, to) + "\"}}}}}";
					final Answer a = this.call("PUT", items + "/" + item[0], "application/json", body.getBytes(StandardCharsets.UTF_8), "application/json");
					if (a.ok())
					{
						moved++;
					}
					else
					{
						this.failures.add("icon of " + perspective + " item " + item[0] + ": HTTP " + a.status);
					}
				}
				LOG.info("ebx-higher-ed: icons of " + perspective + ": " + moved + " pointed to " + to + ".");
			}
		}

		private void assets() throws IOException
		{
			final String target = setting("HIGHERED_ASSETS_DIR");
			if (target == null)
			{
				LOG.info("ebx-higher-ed: DAM files: skipped (set HIGHERED_ASSETS_DIR to the folder that holds the drive folders HigherEdImages and HigherEdDocuments).");
				return;
			}
			int copied = 0;
			final Set<String> paths = HigherEdAutoInstaller.allPaths(this.context, "/WEB-INF/assets/");
			for (final String path : paths)
			{
				final Path out = Paths.get(target, path.substring("/WEB-INF/assets/".length()));
				if (Files.exists(out))
				{
					continue;
				}
				try (InputStream in = this.context.getResourceAsStream(path))
				{
					if (in == null)
					{
						continue;
					}
					Files.createDirectories(out.getParent());
					Files.copy(in, out, StandardCopyOption.REPLACE_EXISTING);
					copied++;
				}
			}
			LOG.info("ebx-higher-ed: DAM files: " + copied + " copied to " + target + " (" + paths.size() + " packaged; existing files kept).");
		}

		/** ebx-privacy registration (optional module): see PrivacyRegistration. */
		private void privacy()
		{
			try
			{
				final byte[] spec = this.read("/WEB-INF/staging/config/privacy_domain.json");
				final PrivacyRegistration registration = new PrivacyRegistration((method, path, json) -> this.call(method, path,
					"application/json", json == null ? null : json.getBytes(StandardCharsets.UTF_8), "application/json"));
				final String missing = spec == null ? "privacy_domain.json is not packaged" : registration.missing();
				if (missing != null)
				{
					LOG.info("ebx-higher-ed: privacy registration skipped: " + missing + ".");
					return;
				}
				registration.register(spec);
				for (final String line : registration.log())
				{
					LOG.info("ebx-higher-ed: privacy: " + line + ".");
				}
			}
			catch (final IOException e)
			{
				this.failures.add("privacy registration: " + e.getMessage());
			}
		}

		private void report(final String what, final Answer a)
		{
			if (a.ok())
			{
				LOG.info("ebx-higher-ed: " + what + ": HTTP " + a.status + ".");
			}
			else
			{
				this.failures.add(what + ": HTTP " + a.status + " " + a.shortBody());
			}
		}

		private byte[] read(final String path) throws IOException
		{
			try (InputStream in = this.context.getResourceAsStream(path))
			{
				if (in == null)
				{
					return null;
				}
				final ByteArrayOutputStream out = new ByteArrayOutputStream();
				final byte[] buffer = new byte[8192];
				int n;
				while ((n = in.read(buffer)) > 0)
				{
					out.write(buffer, 0, n);
				}
				return out.toByteArray();
			}
		}

		private Answer call(final String method, final String path, final String contentType, final byte[] body, final String accept) throws IOException
		{
			final HttpURLConnection c = (HttpURLConnection) new URL(this.base + path).openConnection();
			c.setRequestMethod(method);
			c.setRequestProperty("Authorization", this.auth);
			c.setRequestProperty("Accept", accept);
			c.setConnectTimeout(10000);
			c.setReadTimeout(900000);
			if (body != null)
			{
				c.setDoOutput(true);
				c.setRequestProperty("Content-Type", contentType);
				try (OutputStream out = c.getOutputStream())
				{
					out.write(body);
				}
			}
			final int status = c.getResponseCode();
			String text = "";
			try (InputStream in = status >= 400 ? c.getErrorStream() : c.getInputStream())
			{
				if (in != null)
				{
					final ByteArrayOutputStream out = new ByteArrayOutputStream();
					final byte[] buffer = new byte[8192];
					int n;
					while ((n = in.read(buffer)) > 0 && out.size() < 1_000_000)
					{
						out.write(buffer, 0, n);
					}
					text = out.toString("UTF-8");
				}
			}
			finally
			{
				c.disconnect();
			}
			return new Answer(status, text);
		}
	}

	/**
	 * The menu items of a data REST answer whose icon address starts with {@code pFrom}: {id, address}. Reads the rows one by
	 * one ({@code "id":{"content":N}} starts a row), so it needs no JSON library.
	 */
	static List<String[]> iconsToMove(final String pBody, final String pFrom)
	{
		final List<String[]> out = new ArrayList<String[]>();
		final java.util.regex.Matcher ids = java.util.regex.Pattern.compile("\"id\":\\{\"content\":(\\d+)\\}").matcher(pBody);
		final List<int[]> starts = new ArrayList<int[]>();
		while (ids.find())
		{
			starts.add(new int[] { ids.start(), Integer.parseInt(ids.group(1)) });
		}
		final java.util.regex.Pattern ref = java.util.regex.Pattern.compile("\"reference\":\\{\"content\":\"(" + java.util.regex.Pattern.quote(pFrom) + "[^\"]*)\"");
		for (int i = 0; i < starts.size(); i++)
		{
			final int end = i + 1 < starts.size() ? starts.get(i + 1)[0] : pBody.length();
			final String row = pBody.substring(starts.get(i)[0], end);
			final java.util.regex.Matcher m = ref.matcher(row);
			if (m.find())
			{
				out.add(new String[] { String.valueOf(starts.get(i)[1]), m.group(1) });
			}
		}
		return out;
	}

	/** The JSON values of the array {@code "key": [...]} at any depth of the first match, each as text. No JSON library. */
	static List<String> arrayItems(final String pJson, final String pKey)
	{
		final List<String> out = new ArrayList<String>();
		final int k = pJson.indexOf("\"" + pKey + "\"");
		if (k < 0)
		{
			return out;
		}
		int i = pJson.indexOf('[', k);
		if (i < 0)
		{
			return out;
		}
		int depth = 0;
		int start = -1;
		boolean inString = false;
		for (i = i + 1; i < pJson.length(); i++)
		{
			final char c = pJson.charAt(i);
			if (inString)
			{
				if (c == '\\')
				{
					i++;
				}
				else if (c == '"')
				{
					inString = false;
				}
				continue;
			}
			if (c == '"')
			{
				inString = true;
			}
			else if (c == '{' || c == '[')
			{
				if (depth == 0)
				{
					start = i;
				}
				depth++;
			}
			else if (c == '}' || c == ']')
			{
				if (depth == 0)
				{
					break;
				}
				depth--;
				if (depth == 0)
				{
					out.add(pJson.substring(start, i + 1));
				}
			}
		}
		return out;
	}

	/** The JSON object {@code "key": {...}} (first match) as text, or null. */
	static String objectItem(final String pJson, final String pKey)
	{
		final int k = pJson.indexOf("\"" + pKey + "\"");
		if (k < 0)
		{
			return null;
		}
		final int colon = pJson.indexOf(':', k);
		int i = colon + 1;
		while (i < pJson.length() && Character.isWhitespace(pJson.charAt(i)))
		{
			i++;
		}
		if (i >= pJson.length() || pJson.charAt(i) != '{')
		{
			return null;
		}
		final List<String> one = HigherEdAutoInstaller.arrayItems("{\"x\":[" + pJson.substring(i) , "x");
		return one.isEmpty() ? null : one.get(0);
	}

	/** Whether a matching policy names a merge policy ({@code "mergePolicyCode"} not null). */
	static boolean namesMergePolicy(final String pPolicy)
	{
		return java.util.regex.Pattern.compile("\"mergePolicyCode\"\\s*:\\s*\"").matcher(pPolicy).find();
	}

	/** The report's overall status ("status":"…"), or "" when absent. */
	static String reportStatus(final String pReport)
	{
		final java.util.regex.Matcher m = java.util.regex.Pattern.compile("\"status\"\\s*:\\s*\"([A-Z_]+)\"").matcher(pReport);
		String last = "";
		while (m.find())
		{
			last = m.group(1);
		}
		return last;
	}

	static boolean reportFailed(final String pReport)
	{
		final String status = HigherEdAutoInstaller.reportStatus(pReport);
		return "FAILED".equals(status) || "ABORTED".equals(status);
	}

	/** What a staging report says is missing (error messages only, one line per missing element). */
	static List<String> blockingMessages(final String pReport)
	{
		final java.util.Set<String> out = new java.util.LinkedHashSet<String>();
		final java.util.regex.Matcher m = java.util.regex.Pattern.compile("\\{\"content\":\"((?:[^\"\\\\]|\\\\.)*)\",\"level\":\"error\"\\}").matcher(pReport);
		while (m.find())
		{
			final String text = m.group(1);
			final java.util.regex.Matcher what = java.util.regex.Pattern.compile("because '([^']+)' is missing").matcher(text);
			out.add(what.find() ? what.group(1) : (text.length() > 160 ? text.substring(0, 160) + "…" : text));
		}
		return new ArrayList<String>(out);
	}

	/** Every resource path under a folder of the web application, recursively. */
	static Set<String> allPaths(final ServletContext pContext, final String pFolder)
	{
		final Set<String> out = new java.util.TreeSet<String>();
		final Set<String> here = pContext.getResourcePaths(pFolder);
		if (here == null)
		{
			return out;
		}
		for (final String p : here)
		{
			if (p.endsWith("/"))
			{
				out.addAll(HigherEdAutoInstaller.allPaths(pContext, p));
			}
			else
			{
				out.add(p);
			}
		}
		return out;
	}

	/** An HTTP answer: status and body (cut at 1 MB). */
	static final class Answer
	{
		final int status;
		final String body;

		Answer(final int pStatus, final String pBody)
		{
			this.status = pStatus;
			this.body = pBody == null ? "" : pBody;
		}

		/** Whether an MCP tool answer says success (the tool's JSON travels as an escaped text inside the JSON-RPC answer). */
		static boolean success(final String pBody)
		{
			return pBody.contains("\\\"success\\\":true") || pBody.contains("\"success\":true");
		}

		boolean ok()
		{
			return this.status >= 200 && this.status < 300;
		}

		String shortBody()
		{
			final String b = this.body.replaceAll("\\s+", " ");
			return b.length() > 240 ? b.substring(0, 240) + "…" : b;
		}
	}
}
