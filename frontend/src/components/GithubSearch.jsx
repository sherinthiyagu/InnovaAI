import { useEffect, useState } from "react";
import { useSearchParams } from "react-router-dom";
import { searchGithub } from "../services/api";

export default function GithubSearch() {
  const [searchParams] = useSearchParams();

  const [query, setQuery] = useState("");
  const [results, setResults] = useState([]);
  const [message, setMessage] = useState("");

  useEffect(() => {
    const urlQuery = searchParams.get("q");

    if (!urlQuery) {
      setMessage("No GitHub search query found.");
      return;
    }

    setQuery(urlQuery);
    handleSearch(urlQuery);
  }, [searchParams]);

  async function handleSearch(searchQuery) {
    if (!searchQuery.trim()) return;

    try {
      setMessage("Searching GitHub...");
      setResults([]);

      const data = await searchGithub(searchQuery);

      console.log("GitHub Results:", data);

      if (data.success) {
        setResults(data.results || []);

        if ((data.results || []).length === 0) {
          setMessage("No related GitHub projects found.");
        } else {
          setMessage("");
        }
      } else {
        setMessage("GitHub search failed.");
      }
    } catch (error) {
      console.error("GitHub Search Error:", error);
      setMessage("Unable to search GitHub.");
    }
  }

  return (
    <div>
      <h1>Related GitHub Projects</h1>

      <p>
        <strong>Search:</strong> {query}
      </p>

      {message && <p>{message}</p>}

      <p>Results found: {results.length}</p>

      {results.map((repo, index) => (
        <div key={index}>
          <h2>{repo.title}</h2>

          <p>{repo.description}</p>

          <p>
            ⭐ {repo.stars} | Language: {repo.language}
          </p>

          <p>
            Relevance: {repo.relevance_score}
          </p>

          <a
            href={repo.url}
            target="_blank"
            rel="noopener noreferrer"
          >
            View on GitHub
          </a>

          <hr />
        </div>
      ))}
    </div>
  );
}