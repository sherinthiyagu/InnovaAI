/*
 * Citation helpers (APA 7 and IEEE) built only from stored fields:
 * authors, title, published_date, source, doi, url.
 * Missing fields are left out; nothing is invented.
 */

function parseAuthors(raw) {
  if (!raw) return [];

  let list = [];

  if (Array.isArray(raw)) {
    list = raw;
  } else if (typeof raw === "string") {
    const text = raw.trim();

    if (text.startsWith("[")) {
      try {
        const parsed = JSON.parse(text);
        if (Array.isArray(parsed)) list = parsed;
      } catch {
        /* fall through to splitting */
      }
    }

    if (list.length === 0) {
      list = text.split(/;|,|\sand\s/);
    }
  }

  return list
    .map((entry) => {
      if (entry && typeof entry === "object") {
        const first = entry.given || entry.firstName || "";
        const last = entry.family || entry.lastName || "";

        return String(
          entry.name ||
            entry.fullName ||
            entry.display_name ||
            entry.displayName ||
            `${first} ${last}`
        ).trim();
      }

      return String(entry).trim();
    })
    .filter(Boolean);
}

function splitName(name) {
  const parts = name.split(/\s+/);

  // Name stored only as initials (e.g. "M. P. G. P."): keep as given.
  // Detected when the last word is a single letter, so there is no surname.
  const lastWord = parts[parts.length - 1].replace(
    /[^A-Za-z\u00C0-\u024F]/g,
    ""
  );

  const lastRaw = parts[parts.length - 1];

  if (
    lastWord.length <= 1 ||
    /^[A-Za-z](\.[A-Za-z])+\.?$/.test(lastRaw)
  ) {
    const words = name
      .replace(/\./g, ". ")
      .split(/\s+/)
      .filter(Boolean)
      .map((w) => {
        const letters = w.replace(/[^A-Za-z\u00C0-\u024F]/g, "");
        return letters.length === 1 ? `${letters.toUpperCase()}.` : letters;
      })
      .filter(Boolean);

    return {
      last: words.join(" "),
      initials: [],
    };
  }

  const particles = /^(van|von|de|der|den|da|di|del|la|le|bin|ibn|al|el)$/i;

  let lastStart = parts.length - 1;
  while (lastStart > 1 && particles.test(parts[lastStart - 1])) {
    lastStart -= 1;
  }

  const last = parts.slice(lastStart).join(" ");
  const given = parts.slice(0, lastStart);
  const initials = given
    .map((p) => p.replace(/[^A-Za-z\u00C0-\u024F]/g, "").charAt(0))
    .filter(Boolean)
    .map((c) => `${c.toUpperCase()}.`);

  return { last, initials };
}

const SOURCE_NAMES = {
  openalex: "OpenAlex",
  arxiv: "arXiv",
  github: "GitHub",
  crossref: "Crossref",
  doaj: "DOAJ",
  pubmed: "PubMed",
  kaggle: "Kaggle",
  huggingface: "Hugging Face",
  zenodo: "Zenodo",
  openaire: "OpenAIRE",
  semantic_scholar: "Semantic Scholar",
  "semantic scholar": "Semantic Scholar",
  semanticscholar: "Semantic Scholar",
};

function getSource(item) {
  const raw = String(item.source || "").trim();
  return SOURCE_NAMES[raw.toLowerCase()] || raw;
}

function getYear(date) {
  const match = String(date || "").match(/(19|20)\d{2}/);
  return match ? match[0] : "n.d.";
}

function getLink(item) {
  if (item.doi) {
    const doi = String(item.doi).trim();
    return /^https?:\/\//i.test(doi)
      ? doi
      : `https://doi.org/${doi.replace(/^doi:\s*/i, "")}`;
  }
  return item.url || "";
}

function endWithPeriod(text) {
  return /[.?!]$/.test(text) ? text : `${text}.`;
}

export function formatAPA(item) {
  const authors = parseAuthors(item.authors)
    .slice(0, 20)
    .map(splitName)
    .map(({ last, initials }) =>
      initials.length ? `${last}, ${initials.join(" ")}` : last
    );

  let authorText = "";
  if (authors.length === 1) {
    authorText = authors[0];
  } else if (authors.length === 2) {
    authorText = `${authors[0]}, & ${authors[1]}`;
  } else if (authors.length > 2) {
    authorText = `${authors.slice(0, -1).join(", ")}, & ${
      authors[authors.length - 1]
    }`;
  }

  const year = `(${getYear(item.published_date)})`;
  const title = endWithPeriod((item.title || "Untitled").trim());
  const kind = getSource(item) === "GitHub" ? " [Computer software]" : "";
  const link = getLink(item);

  const bareTitle = title.replace(/\.$/, "");

  const head = authorText
    ? `${endWithPeriod(authorText)} ${year}.`
    : `${bareTitle}${kind}. ${year}.`;

  const body = authorText ? `${bareTitle}${kind}.` : "";

  return [head, body, getSource(item) ? `${getSource(item)}.` : "", link]
    .filter(Boolean)
    .join(" ");
}

export function formatIEEE(item, number = 1) {
  const names = parseAuthors(item.authors)
    .map(splitName)
    .map(({ last, initials }) =>
      initials.length ? `${initials.join(" ")} ${last}` : last
    );

  let authorText = "";
  if (names.length > 6) {
    authorText = `${names[0]} et al.`;
  } else if (names.length === 2) {
    authorText = `${names[0]} and ${names[1]}`;
  } else if (names.length > 2) {
    authorText = `${names.slice(0, -1).join(", ")}, and ${
      names[names.length - 1]
    }`;
  } else if (names.length === 1) {
    authorText = names[0];
  }

  const title = `"${(item.title || "Untitled").trim().replace(/[.,]$/, "")},"`;
  const year = getYear(item.published_date);
  const link = getLink(item);

  const parts = [
    authorText ? `${authorText},` : "",
    title,
    getSource(item) ? `${getSource(item)},` : "",
    year.endsWith(".") ? year : `${year}.`,
  ].filter(Boolean);

  const online = link ? ` [Online]. Available: ${link}` : "";

  return `[${number}] ${parts.join(" ")}${online}`;
}

/*
 * Copy text to the clipboard. Falls back to a hidden textarea
 * when the Clipboard API is blocked. Returns true on success.
 */
export async function copyText(text) {
  try {
    if (navigator.clipboard && window.isSecureContext) {
      await navigator.clipboard.writeText(text);
      return true;
    }
  } catch {
    /* use the fallback below */
  }

  try {
    const area = document.createElement("textarea");
    area.value = text;
    area.style.position = "fixed";
    area.style.opacity = "0";
    document.body.appendChild(area);
    area.focus();
    area.select();
    const ok = document.execCommand("copy");
    document.body.removeChild(area);
    return ok;
  } catch {
    return false;
  }
}
