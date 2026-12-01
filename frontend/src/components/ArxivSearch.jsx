import { useEffect, useState } from "react";
import { useSearchParams } from "react-router-dom";
import { searchArxiv } from "../services/api";

export default function ArxivSearch() {
  const [searchParams] = useSearchParams();

  const [query, setQuery] = useState("");
  const [results, setResults] = useState([]);
  const [message, setMessage] = useState("");

  useEffect(() => {
    const urlQuery = searchParams.get("q");

    if (urlQuery) {
      setQuery(urlQuery);
      handleSearch(urlQuery);
    }
  }, [searchParams]);

  async function handleSearch(searchQuery = query) {
    if (!searchQuery.trim()) return;

    try {
      setMessage("");

      const data = await searchArxiv(searchQuery);

      console.log("arXiv Results:", data);

      if (data.success) {
        setResults(data.results || []);
      } else {
        setMessage("arXiv search failed.");
      }
    } catch (error) {
      console.error("arXiv Search Error:", error);
      setMessage("Unable to search arXiv.");
    }
  }

  return (
    <div>
      <h1>Related Research Papers</h1>

      <input
        type="text"
        placeholder="Search arXiv..."
        value={query}
        onChange={(e) => setQuery(e.target.value)}
      />

      <button
        type="button"
        onClick={() => handleSearch()}
      >
        Search arXiv
      </button>

      {message && <p>{message}</p>}

      <p>Results found: {results.length}</p>

      {results.map((paper, index) => (
        <div key={index}>
          <h2>{paper.title}</h2>

          <p>
            <strong>Authors:</strong>{" "}
            {paper.authors?.join(", ")}
          </p>

          <p>{paper.description}</p>

          <p>
            <strong>Published:</strong>{" "}
            {paper.published}
          </p>

          <a
            href={paper.url}
            target="_blank"
            rel="noopener noreferrer"
          >
            View Research Paper
          </a>

          <hr />
        </div>
      ))}
    </div>
  );
}