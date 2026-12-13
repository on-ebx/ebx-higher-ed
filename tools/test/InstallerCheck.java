package com.on.ebx.highered;

import java.util.List;

/** Server-less checks of HigherEdAutoInstaller's parsing helpers. Run by tools/test.sh. */
public final class InstallerCheck
{
	private static int failed;

	public static void main(final String[] args)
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
