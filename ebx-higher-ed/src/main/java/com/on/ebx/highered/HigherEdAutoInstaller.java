package com.on.ebx.highered;

import java.io.ByteArrayOutputStream;
import java.io.InputStream;
import java.io.OutputStream;
import java.net.HttpURLConnection;
import java.net.URL;
import java.nio.charset.StandardCharsets;
import java.util.Base64;
import java.util.logging.Level;
import java.util.logging.Logger;

import jakarta.servlet.ServletContext;
import jakarta.servlet.ServletContextEvent;
import jakarta.servlet.ServletContextListener;
import jakarta.servlet.annotation.WebListener;

/**
 * Installs the Higher Ed accelerator on first deployment.
 *
 * <p>Off unless the environment (or JVM system properties) names a technical account:
 * {@code HIGHERED_INSTALL_URL} (for example http://localhost:8080), {@code HIGHERED_INSTALL_USER} and
 * {@code HIGHERED_INSTALL_PASSWORD}. No credential is stored in the module.</p>
 *
 * <p>Once EBX answers, it checks whether the HigherEdMastering dataspace exists. If not, it posts the
 * packaged staging archive ({@code WEB-INF/staging/ebx.higher.ed.zip}) to the staging REST API, which
 * creates the dataspaces, data models, datasets, workflow models and publications, perspective, views,
 * profiles and digital-asset drives in one step, then upserts the layout and launcher rows packaged under
 * {@code WEB-INF/staging/config}. Matching rules are applied by {@code tools/apply_config.py}.
 * Set {@code HIGHERED_INSTALL_FORCE=true} to import over an existing installation.</p>
 */
@WebListener
public class HigherEdAutoInstaller implements ServletContextListener {

	private static final Logger LOG = Logger.getLogger("ebx-higher-ed");
	private static final String STAGING = "/ebx-dataservices/rest/staging/v1";
	private static final String DATA = "/ebx-dataservices/rest/data/v1";

	@Override
	public void contextInitialized(ServletContextEvent event) {
		final String base = setting("HIGHERED_INSTALL_URL");
		final String user = setting("HIGHERED_INSTALL_USER");
		final String password = setting("HIGHERED_INSTALL_PASSWORD");
		if (base == null || user == null || password == null) {
			LOG.info("ebx-higher-ed: automatic install is off (HIGHERED_INSTALL_URL/USER/PASSWORD not set).");
			return;
		}
		final ServletContext context = event.getServletContext();
		final String auth = "Basic " + Base64.getEncoder().encodeToString((user + ":" + password).getBytes(StandardCharsets.UTF_8));
		final boolean force = "true".equalsIgnoreCase(setting("HIGHERED_INSTALL_FORCE"));
		Thread worker = new Thread(() -> install(context, base.replaceAll("/+$", ""), auth, force), "ebx-higher-ed-installer");
		worker.setDaemon(true);
		worker.start();
	}

	private static String setting(String name) {
		String value = System.getenv(name);
		if (value == null || value.isEmpty()) value = System.getProperty(name);
		return value == null || value.isEmpty() ? null : value;
	}

	private void install(ServletContext context, String base, String auth, boolean force) {
		try {
			if (!waitForEbx(base, auth)) {
				LOG.warning("ebx-higher-ed: EBX did not answer within 10 minutes; automatic install skipped.");
				return;
			}
			int existing = call("GET", base + DATA + "/BHigherEdMastering", auth, null, null)[0];
			if (existing == 200 && !force) {
				LOG.info("ebx-higher-ed: already installed (HigherEdMastering exists); nothing to do.");
				return;
			}
			byte[] archive = read(context, "/WEB-INF/staging/ebx.higher.ed.zip");
			if (archive == null) {
				LOG.warning("ebx-higher-ed: WEB-INF/staging/ebx.higher.ed.zip is missing from the module.");
				return;
			}
			int[] imported = call("POST", base + STAGING + "/archives", auth, "application/zip", archive);
			LOG.info("ebx-higher-ed: staging import answered HTTP " + imported[0] + ".");
			if (imported[0] >= 300) return;
			upsert(context, base, auth, "forms.json", "BLayoutDesigner/LayoutDesigner/root/FormLayout");
			upsert(context, base, auth, "explorers.json", "BLayoutDesigner/LayoutDesigner/root/ExplorerLayout");
			upsert(context, base, auth, "launchers.json", "BTechnicalConfiguration/TechnicalConfiguration/root/WorkflowLauncher");
			LOG.info("ebx-higher-ed: installed. Run tools/apply_config.py once to apply the matching rules.");
		} catch (Exception e) {
			LOG.log(Level.WARNING, "ebx-higher-ed: automatic install failed", e);
		}
	}

	private boolean waitForEbx(String base, String auth) throws InterruptedException {
		for (int i = 0; i < 120; i++) {
			try {
				if (call("GET", base + STAGING + "/domains", auth, null, null)[0] == 200) return true;
			} catch (Exception ignored) {
				// EBX is still starting
			}
			Thread.sleep(5000);
		}
		return false;
	}

	/** Posts the packaged rows file as-is: each row is already in the data REST "rows" shape. */
	private void upsert(ServletContext context, String base, String auth, String file, String table) throws Exception {
		byte[] rows = read(context, "/WEB-INF/staging/config/rest/" + file);
		if (rows == null) {
			LOG.info("ebx-higher-ed: " + file + " not packaged; skipped.");
			return;
		}
		int[] answer = call("POST", base + DATA + "/" + table + "?updateOrInsert=true", auth, "application/json", rows);
		LOG.info("ebx-higher-ed: " + file + " upsert answered HTTP " + answer[0] + ".");
	}

	private static byte[] read(ServletContext context, String path) throws Exception {
		try (InputStream in = context.getResourceAsStream(path)) {
			if (in == null) return null;
			ByteArrayOutputStream out = new ByteArrayOutputStream();
			byte[] buffer = new byte[8192];
			int n;
			while ((n = in.read(buffer)) > 0) out.write(buffer, 0, n);
			return out.toByteArray();
		}
	}

	private static int[] call(String method, String url, String auth, String contentType, byte[] body) throws Exception {
		HttpURLConnection c = (HttpURLConnection) new URL(url).openConnection();
		c.setRequestMethod(method);
		c.setRequestProperty("Authorization", auth);
		c.setConnectTimeout(10000);
		c.setReadTimeout(600000);
		if (body != null) {
			c.setDoOutput(true);
			c.setRequestProperty("Content-Type", contentType);
			try (OutputStream out = c.getOutputStream()) {
				out.write(body);
			}
		}
		int status = c.getResponseCode();
		c.disconnect();
		return new int[] { status };
	}
}
