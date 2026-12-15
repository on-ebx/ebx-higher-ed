package com.on.ebx.highered;

import java.util.List;

/** Server-less checks of HigherEdAutoInstaller's parsing helpers. Run by tools/test.sh. */
public final class InstallerCheck
{
	private static int failed;

	public static void main(final String[] args) throws java.io.IOException
	{
		final String body = "{\"rows\":[{\"content\":{\"id\":{\"content\":2636},\"name\":{\"content\":\"timeline\"},"
			+ "\"icon\":{\"content\":{\"type\":{\"content\":\"url\"},\"reference\":{\"content\":\"/ebx-connectors/www/common/people360/icons/timeline.svg\"}}}}},"
			+ "{\"content\":{\"id\":{\"content\":2637},\"name\":{\"content\":\"section\"},\"icon\":{\"content\":null}}},"
			+ "{\"content\":{\"id\":{\"content\":2638},\"icon\":{\"content\":{\"type\":{\"content\":\"url\"},\"reference\":{\"content\":\"/ebx-higher-ed/www/people360/icons/a.svg\"}}}}},"
			+ "{\"content\":{\"id\":{\"content\":2639},\"icon\":{\"content\":{\"type\":{\"content\":\"url\"},\"reference\":{\"content\":\"/ebx-connectors/www/common/people360/icons/b.svg\"}}}}}]}";
		final List<String[]> items = HigherEdAutoInstaller.iconsToMove(body, "/ebx-connectors/www/common/people360/");
		check(items.size() == 2, "two icons to move (one without icon, one already moved)");
		check("2636".equals(items.get(0)[0]) && items.get(0)[1].endsWith("timeline.svg"), "first item: its id and address");
		check("2639".equals(items.get(1)[0]), "the last row is read to its end");
		check(HigherEdAutoInstaller.iconsToMove("{\"rows\":[]}", "/x/").isEmpty(), "no rows: nothing to move");

		check(HigherEdAutoInstaller.Answer.success("{\"result\":{\"content\":[{\"text\":\"{\\\"success\\\":true}\"}]}}"), "MCP success inside an escaped text");
		check(!HigherEdAutoInstaller.Answer.success("{\"result\":{\"content\":[{\"text\":\"{\\\"success\\\":false}\"}]}}"), "MCP failure");
		check(new HigherEdAutoInstaller.Answer(204, null).ok() && !new HigherEdAutoInstaller.Answer(409, "x").ok(), "HTTP status");
		final String report = "{\"domain\":\"ebx.higher.ed\",\"messages\":[{\"content\":\"Can't create or update 'DatamodelPublication:HigherEdStaging' because 'Dataset:Reference Data Hub' is missing (as [used dataset]) in the repository.\",\"level\":\"error\"},"
			+ "{\"content\":\"For 'DigitalAssetComponent:X', because 'Profile:null' is missing. This will not prevent completion.\",\"level\":\"warning\"},"
			+ "{\"content\":\"Again because 'Dataset:Reference Data Hub' is missing\",\"level\":\"error\"}],\"reportItems\":[{\"status\":\"SKIPPED\"}],\"status\":\"FAILED\"}";
		check(HigherEdAutoInstaller.reportFailed(report), "a FAILED report is a failure (the last status is the report's)");
		check(HigherEdAutoInstaller.blockingMessages(report).equals(java.util.Arrays.asList("Dataset:Reference Data Hub")), "missing elements: errors only, each once");
		check(!HigherEdAutoInstaller.reportFailed("{\"messages\":[],\"status\":\"SUCCESS\"}"), "a successful report");
		// Person matching: split the packaged configuration the way the installer does
		final String person = new String(java.nio.file.Files.readAllBytes(java.nio.file.Paths.get(System.getProperty("highered.root", "."), "staging/matching/Person.json")), java.nio.charset.StandardCharsets.UTF_8);
		final List<String> policies = HigherEdAutoInstaller.arrayItems(person, "matchingPolicies");
		check(policies.size() == 2, "Person.json: two matching policies read");
		check(policies.stream().filter(HigherEdAutoInstaller::namesMergePolicy).count() == 1, "Person.json: one policy names the merge policy (created after it)");
		check(HigherEdAutoInstaller.arrayItems(person, "mergePolicies").size() == 1, "Person.json: one merge policy read");
		check(HigherEdAutoInstaller.arrayItems(person, "mergePolicies").get(0).contains("\"DISABLED\""), "Person.json: survivorship disabled");
		final String settings = HigherEdAutoInstaller.objectItem(person, "tableSettings");
		check(settings != null && settings.startsWith("{") && settings.endsWith("}") && settings.contains("defaultMatchingPolicy"), "Person.json: table settings read as one object");
		check(HigherEdAutoInstaller.objectItem(person, "trustedSources") != null, "Person.json: trusted sources read");
		check(HigherEdAutoInstaller.arrayItems("{\"a\":[{\"s\":\"x]}\"},[1]]}", "a").size() == 2, "brackets inside strings are ignored");
		if (failed > 0)
		{
			System.out.println(failed + " installer check(s) failed");
			System.exit(1);
		}
		System.out.println("Installer checks passed");
	}

	private static void check(final boolean ok, final String what)
	{
		System.out.println((ok ? "ok   " : "FAIL ") + what);
		if (!ok)
		{
			failed++;
		}
	}
}
