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
 * and {@code HIGHERED_INSTALL_PASSWORD} (an administrator). It then waits for EBX to answer and runs, in order:</p>
 * <ol>
 * <li>the Selection Studio workflow roles in the directory (upsert);</li>
 * <li>the packaged staging archive {@code WEB-INF/staging/ebx.higher.ed.zip}, when the {@code HigherEdMastering} dataspace
 * does not exist yet: dataspaces, data models and publications, datasets with their data, workflow models and publications,
 * the three perspectives and their permissions, views, DAM components and drives;</li>
 * <li>Match and Merge: {@code WEB-INF/staging/matching/<Table>.json} through EBX's Match and Merge MCP endpoint, Person last;
 * a table that already has a configuration is left alone;</li>
 * <li>the Layout Designer forms, explorers and home pages and the toolbox workflow launchers (upsert by key);</li>
 * <li>the DAM files of the two drives, copied from {@code WEB-INF/assets} into {@code HIGHERED_ASSETS_DIR} (the folder that
 * holds the drive folders, e.g. {@code <ebx home>/../ebx-ps-fasttrack-data/assets}); skipped when it is not set.</li>
 * </ol>
 * <p>Every step is idempotent: a restart re-applies the configuration rows and leaves data and matching alone. Optional:
 * {@code HIGHERED_INSTALL_FORCE=true} imports the archive over an existing installation; {@code HIGHERED_FORCE_MATCHING=true}
 * replaces existing Match and Merge configurations (their exclusion decisions are lost); {@code HIGHERED_MATCH_MCP} names the
 * Match and Merge MCP server when it is neither {@code match-merge-admin} nor {@code match-merge}.</p>
 * <p>Each step logs a line starting with {@code ebx-higher-ed:}; the last one says whether everything succeeded.</p>
 */
@WebListener
public class HigherEdAutoInstaller implements ServletContextListener
{
	private static final Logger LOG = Logger.getLogger("ebx-higher-ed");
	private static final String STAGING = "/ebx-dataservices/rest/staging/v1";
	private static final String DATA = "/ebx-dataservices/rest/data/v1";
	private static final String MCP = "/ebx-assistant/mcp/v1/";
	private static final String MODEL = "urn:ebx:publication:UMassPeople360";
	private static final String[] MATCH_TABLES = { "PersonAddress", "PersonContactPoint", "PersonIdentifier", "Person" };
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
				this.matching();
				this.rows("forms.json", "BLayoutDesigner/LayoutDesigner/root/FormLayout");
				this.rows("explorers.json", "BLayoutDesigner/LayoutDesigner/root/ExplorerLayout");
				this.rows("homepages.json", "BLayoutDesigner/LayoutDesigner/root/HomePage");
				this.rows("launchers.json", "BTechnicalConfiguration/TechnicalConfiguration/root/WorkflowLauncher");
				this.icons();
				this.assets();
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
				LOG.info("ebx-higher-ed: staging archive: already installed (HigherEdMastering exists), not imported again.");
				return true;
			}
			final byte[] zip = this.read("/WEB-INF/staging/ebx.higher.ed.zip");
			if (zip == null)
			{
				this.failures.add("WEB-INF/staging/ebx.higher.ed.zip is missing from the module");
				return false;
			}
			// a dry run first: it lists what the archive needs and this server lacks (Reference Data Hub, add-ons...)
			final String query = "?asyncImport=false&importDefinition=true" + (flag("HIGHERED_INSTALL_FORCE") ? "&forceUpdateOnSameHash=true" : "");
			final Answer dry = this.call("POST", STAGING + "/archives" + query + "&dryRun=true", "application/octet-stream", zip, "application/json");
			final List<String> missing = HigherEdAutoInstaller.blockingMessages(dry.body);
			if (!dry.ok() || HigherEdAutoInstaller.reportFailed(dry.body))
			{
				this.failures.add("staging archive check: HTTP " + dry.status + (missing.isEmpty() ? " " + dry.shortBody() : ", missing on this server: " + String.join("; ", missing)));
				if (missing.stream().anyMatch(m -> m.contains("Reference Data Hub")))
				{
					LOG.warning("ebx-higher-ed: install Reference Data Hub (ebx-reference-data 1.5 or later) first, then restart: Higher Ed's country, state and language fields refer to its dataset.");
				}
				return false;
			}
			final Answer a = this.call("POST", STAGING + "/archives" + query, "application/octet-stream", zip, "application/json");
			if (!a.ok() || HigherEdAutoInstaller.reportFailed(a.body))
			{
				this.failures.add("staging archive import: HTTP " + a.status + " " + String.join("; ", HigherEdAutoInstaller.blockingMessages(a.body)));
				return false;
			}
			LOG.info("ebx-higher-ed: staging archive imported (" + HigherEdAutoInstaller.reportStatus(a.body) + ").");
			return true;
		}

		private void matching() throws IOException
		{
			for (final String table : MATCH_TABLES)
			{
				final byte[] config = this.read("/WEB-INF/staging/matching/" + table + ".json");
				if (config == null)
				{
					continue;
				}
				final String args = "{\"table\":\"/root/" + table + "\",\"dataModel\":\"" + MODEL + "\"";
				final Answer existing = this.tool("get_matching_config", args + "}");
				if (existing != null && existing.ok() && Answer.success(existing.body) && !flag("HIGHERED_FORCE_MATCHING"))
				{
					LOG.info("ebx-higher-ed: matching /root/" + table + ": already configured, kept.");
					continue;
				}
				final Answer applied = this.tool("apply_matching_config", args + ",\"config\":" + new String(config, StandardCharsets.UTF_8) + "}");
				if (applied != null && applied.ok() && Answer.success(applied.body))
				{
					LOG.info("ebx-higher-ed: matching /root/" + table + ": applied.");
				}
				else
				{
					this.failures.add("matching /root/" + table + (applied == null ? ": no Match and Merge MCP server" : ": " + applied.shortBody()));
				}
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
