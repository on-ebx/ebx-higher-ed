package com.on.ebx.highered;

import java.io.IOException;
import java.net.URLEncoder;
import java.nio.charset.StandardCharsets;
import java.util.ArrayList;
import java.util.HashSet;
import java.util.Iterator;
import java.util.List;
import java.util.Set;

import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.ObjectMapper;
import com.fasterxml.jackson.databind.node.ArrayNode;
import com.fasterxml.jackson.databind.node.ObjectNode;

/**
 * Installer step "privacy": registers Higher Ed People 360 as a domain of ebx-privacy, when that module is on the server
 * with the US higher education regulations (RegisteredDomain.regulations, FERPA, GLBA_SR). Otherwise it says why and
 * does nothing: ebx-privacy is optional.
 *
 * <p>From the packaged {@code privacy_domain.json} (written by {@code tools/privacy_domain.py --spec}): the domain, its
 * tables and personal fields (added when missing, never rewritten: the privacy office may have changed them), the
 * activity "Student directory information (FERPA)" and its purpose. Then every golden person whose
 * {@code ferpaDirectoryBlock} is set is registered in ebx-privacy and gets a REFUSED decision on that purpose.
 * {@code tools/privacy_sync.py} keeps residences, categories and later opt-outs in step.</p>
 */
final class PrivacyRegistration
{
	static final String PRIVACY = "/ebx-dataservices/rest/data/v1/BPrivacy/Privacy/root/";
	static final String PEOPLE = "/ebx-dataservices/rest/data/v1/BHigherEdMastering/HigherEdPeople360/root/";
	static final String CONTRACT = "/ebx-privacy/rest/v1/contract";
	private static final ObjectMapper JSON = new ObjectMapper();

	/** The installer's HTTP access: method, path, JSON body or null. */
	interface Http
	{
		HigherEdAutoInstaller.Answer call(String method, String path, String json) throws IOException;
	}

	private final Http http;
	private final List<String> log = new ArrayList<String>();

	PrivacyRegistration(final Http pHttp)
	{
		this.http = pHttp;
	}

	/** What happened, one line per item, for the installer's log. */
	List<String> log()
	{
		return this.log;
	}

	/**
	 * Why the registration cannot run on this server, or null when it can.
	 */
	String missing() throws IOException
	{
		final HigherEdAutoInstaller.Answer meta = this.http.call("GET", PRIVACY + "RegisteredDomain?includeMeta=true&includeContent=false&pageSize=3", null);
		if (meta.status == 404 || meta.status == 400)
		{
			return "ebx-privacy is not installed (no dataset Privacy)";
		}
		if (!meta.ok())
		{
			return "ebx-privacy did not answer (HTTP " + meta.status + ")";
		}
		boolean regulations = false;
		for (final JsonNode field : JSON.readTree(meta.body).path("meta").path("fields"))
		{
			regulations |= "regulations".equals(field.path("name").asText());
		}
		if (!regulations)
		{
			return "this ebx-privacy has no RegisteredDomain.regulations (install the release with the US higher education regulations)";
		}
		for (final String code : new String[] { "FERPA", "GLBA_SR" })
		{
			if (find("Regulation", "./code='" + code + "'") == null)
			{
				return "this ebx-privacy has no regulation " + code;
			}
		}
		return null;
	}

	void register(final byte[] pSpec) throws IOException
	{
		final JsonNode spec = JSON.readTree(pSpec);
		final JsonNode domainRow = spec.path("domain");
		final String domain = domainRow.path("code").asText();
		final HigherEdAutoInstaller.Answer d = this.http.call("POST", PRIVACY + "RegisteredDomain?updateOrInsert=true",
			rows(content(domainRow)));
		check("RegisteredDomain " + domain, d);
		int tables = 0;
		int added = 0;
		for (final JsonNode table : spec.path("tables"))
		{
			final String path = table.path("tablePath").asText();
			final ObjectNode tableRow = JSON.createObjectNode();
			tableRow.put("domain", domain);
			tableRow.put("tablePath", path);
			tableRow.set("pathToSubject", table.path("pathToSubject"));
			tableRow.put("historized", true);
			tableRow.set("onErasure", table.path("onErasure"));
			final String predicate = "./domain='" + domain + "' and ./tablePath='" + path + "'";
			String id = idOf(find("RegisteredTable", predicate));
			if (id == null)
			{
				check("RegisteredTable " + path, this.http.call("POST", PRIVACY + "RegisteredTable", rows(content(tableRow))));
				id = idOf(find("RegisteredTable", predicate));
			}
			if (id == null)
			{
				throw new IOException("RegisteredTable " + path + " not found after its creation");
			}
			tables++;
			final Set<String> present = new HashSet<String>();
			for (final JsonNode row : list("PersonalDataField", "./registeredTable='" + id + "'"))
			{
				present.add(row.path("fieldPath").path("content").asText());
			}
			final ArrayNode toAdd = JSON.createArrayNode();
			for (final JsonNode field : table.path("fields"))
			{
				if (present.contains(field.path("fieldPath").asText()))
				{
					continue;
				}
				final ObjectNode f = ((ObjectNode) field.deepCopy());
				f.put("registeredTable", id);
				f.put("status", "VALIDATED");
				toAdd.addObject().set("content", content(f));
			}
			if (toAdd.size() > 0)
			{
				final ObjectNode body = JSON.createObjectNode();
				body.set("rows", toAdd);
				check("PersonalDataField of " + path, this.http.call("POST", PRIVACY + "PersonalDataField", JSON.writeValueAsString(body)));
				added += toAdd.size();
			}
		}
		this.log.add("domain " + domain + ": " + tables + " tables, " + added + " personal fields added");
		final ObjectNode activity = ((ObjectNode) spec.path("activity").deepCopy());
		final String activityPredicate = "./domain='" + domain + "' and ./nameEn='" + activity.path("nameEn").asText() + "'";
		String activityId = idOf(find("ProcessingActivity", activityPredicate));
		if (activityId == null)
		{
			check("ProcessingActivity", this.http.call("POST", PRIVACY + "ProcessingActivity", rows(content(activity))));
			activityId = idOf(find("ProcessingActivity", activityPredicate));
		}
		final ObjectNode purpose = ((ObjectNode) spec.path("purpose").deepCopy());
		purpose.put("activity", activityId);
		final String purposePredicate = "./activity='" + activityId + "' and ./labelEn='" + purpose.path("labelEn").asText() + "'";
		String purposeId = idOf(find("Purpose", purposePredicate));
		if (purposeId == null)
		{
			check("Purpose", this.http.call("POST", PRIVACY + "Purpose", rows(content(purpose))));
			purposeId = idOf(find("Purpose", purposePredicate));
		}
		this.log.add("directory information purpose " + purposeId);
		this.directoryOptOuts(domain, purposeId);
	}

	/** Persons with a FERPA directory block: registered, and a REFUSED decision unless one is already there. */
	private void directoryOptOuts(final String pDomain, final String pPurpose) throws IOException
	{
		int recorded = 0;
		int blocked = 0;
		final HigherEdAutoInstaller.Answer people = this.http.call("GET", PEOPLE + "Person?pageSize=10000&includeSelector=false&includeDetails=false&filter="
			+ encode("./ferpaDirectoryBlock=true and not(./personStatus='Merged')"), null);
		check("persons with a directory block", people);
		for (final JsonNode row : JSON.readTree(people.body).path("rows"))
		{
			final String key = row.path("content").path("enterpriseGuid").path("content").asText();
			blocked++;
			final ObjectNode person = JSON.createObjectNode();
			person.put("domain", pDomain);
			person.put("recordKey", key);
			contract("subject.register", person.deepCopy());
			final ObjectNode check = person.deepCopy();
			check.put("purpose", pPurpose);
			final JsonNode result = contract("consent.check", check).path("results").path(0);
			final String reason = result.path("reason").asText();
			if (!"CONSENT_REFUSED".equals(reason) && !"CONSENT_WITHDRAWN".equals(reason) && !reason.startsWith("PERSON_"))
			{
				final ObjectNode record = check.deepCopy();
				record.put("status", "REFUSED");
				record.put("channel", "Higher Ed People 360");
				record.put("proof", "Person.ferpaDirectoryBlock");
				contract("consent.record", record);
				recorded++;
			}
		}
		this.log.add("FERPA directory opt-outs: " + blocked + " persons, " + recorded + " decisions recorded");
	}

	private JsonNode contract(final String pMethod, final ObjectNode pParams) throws IOException
	{
		final ObjectNode body = JSON.createObjectNode();
		body.put("jsonrpc", "2.0");
		body.put("id", 1);
		body.put("method", pMethod);
		body.set("params", pParams);
		final HigherEdAutoInstaller.Answer a = this.http.call("POST", CONTRACT, JSON.writeValueAsString(body));
		check(pMethod, a);
		final JsonNode answer = JSON.readTree(a.body);
		if (answer.has("error"))
		{
			throw new IOException(pMethod + ": " + answer.path("error"));
		}
		return answer.path("result");
	}

	private JsonNode find(final String pTable, final String pPredicate) throws IOException
	{
		final List<JsonNode> rows = list(pTable, pPredicate);
		return rows.isEmpty() ? null : rows.get(0);
	}

	private List<JsonNode> list(final String pTable, final String pPredicate) throws IOException
	{
		final HigherEdAutoInstaller.Answer a = this.http.call("GET", PRIVACY + pTable + "?pageSize=10000&includeSelector=false&includeDetails=false&filter="
			+ encode(pPredicate), null);
		check(pTable, a);
		final List<JsonNode> out = new ArrayList<JsonNode>();
		for (final JsonNode row : JSON.readTree(a.body).path("rows"))
		{
			out.add(row.path("content"));
		}
		return out;
	}

	private static String idOf(final JsonNode pContent)
	{
		return pContent == null || pContent.path("id").path("content").isMissingNode() ? null : pContent.path("id").path("content").asText();
	}

	/** {"a": 1, "b": [x, y]} → Data Services content {"a": {"content": 1}, "b": {"content": [{"content": x}, …]}}; nulls dropped. */
	static ObjectNode content(final JsonNode pPlain)
	{
		final ObjectNode out = JSON.createObjectNode();
		for (final Iterator<String> names = pPlain.fieldNames(); names.hasNext();)
		{
			final String name = names.next();
			final JsonNode v = pPlain.get(name);
			if (v == null || v.isNull())
			{
				continue;
			}
			if (v.isArray())
			{
				final ArrayNode items = JSON.createArrayNode();
				for (final JsonNode item : v)
				{
					items.addObject().set("content", item);
				}
				out.putObject(name).set("content", items);
			}
			else
			{
				out.putObject(name).set("content", v);
			}
		}
		return out;
	}

	private static String rows(final ObjectNode pContent) throws IOException
	{
		final ObjectNode body = JSON.createObjectNode();
		body.putArray("rows").addObject().set("content", pContent);
		return JSON.writeValueAsString(body);
	}

	private static String encode(final String pText)
	{
		return URLEncoder.encode(pText, StandardCharsets.UTF_8).replace("+", "%20");
	}

	private static void check(final String pWhat, final HigherEdAutoInstaller.Answer pAnswer) throws IOException
	{
		if (!pAnswer.ok())
		{
			throw new IOException(pWhat + ": HTTP " + pAnswer.status + " " + pAnswer.shortBody());
		}
	}
}
