import { useState } from "react";
import { useParams } from "react-router-dom";
import Navbar from "../components/Navbar";
import { askResearchAssistant } from "../services/api";

const SUGGESTIONS = [
  "What approaches do my saved papers use?",
  "What are the limitations of these papers?",
  "What is my research gap?",
];

export default function AssistantChat() {
  const { projectId } = useParams();

  const [messages, setMessages] = useState([]);
  const [input, setInput] = useState("");
  const [loading, setLoading] = useState(false);

  async function send(text) {
    const question = (text ?? input).trim();

    if (question.length < 3 || loading) return;

    setInput("");
    setLoading(true);
    setMessages((current) => [
      ...current,
      { role: "user", text: question },
    ]);

    try {
      const data = await askResearchAssistant(projectId, question);

      if (!data.success) {
        throw new Error(data.message || "The assistant failed.");
      }

      setMessages((current) => [
        ...current,
        {
          role: "ai",
          text: data.answer,
          sources: data.sources || [],
          points: data.points || [],
          question,
        },
      ]);
    } catch (err) {
      console.error(err);
      setMessages((current) => [
        ...current,
        {
          role: "error",
          text: err.message || "Something went wrong.",
        },
      ]);
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="min-h-screen bg-[#241044]">
      <Navbar />

      <div className="mx-auto max-w-4xl px-6 py-10">
        <h1 className="text-3xl font-bold text-white">
          AI Research Assistant
        </h1>

        <p className="mt-2 text-white/70">
          Ask questions about the papers you saved for this project. Answers
          come only from your saved research.
        </p>

        <div className="mt-6 flex flex-wrap gap-2">
          {SUGGESTIONS.map((suggestion) => (
            <button
              key={suggestion}
              onClick={() => send(suggestion)}
              disabled={loading}
              className="rounded-full bg-white/15 px-4 py-2 text-sm text-white hover:bg-white/25 disabled:opacity-50"
            >
              {suggestion}
            </button>
          ))}
        </div>

        <div className="mt-6 space-y-4">
          {messages.map((message, index) => (
            <div
              key={index}
              className={
                message.role === "user"
                  ? "ml-auto max-w-[85%] rounded-3xl bg-[#6d3df5] p-4 text-white"
                  : message.role === "error"
                  ? "max-w-[85%] rounded-3xl bg-red-100 p-4 text-red-700"
                  : "max-w-[85%] rounded-3xl bg-white p-4 text-[#3d4258]"
              }
            >
              <p
                className={`whitespace-pre-wrap leading-7 ${
                  message.role === "ai" ? "font-semibold" : ""
                }`}
              >
                {message.text}
              </p>

              {message.points && message.points.length > 0 && (
                <ul className="mt-3 space-y-3">
                  {message.points.map((point, index) => (
                    <li
                      key={index}
                      className="rounded-2xl bg-[#f3f0fb] p-3 text-sm leading-6"
                    >
                      <span className="mr-2 rounded-full bg-purple-600 px-2 py-0.5 text-xs font-bold text-white">
                        [{point.number}]
                      </span>
                      {point.point}
                      <p className="mt-1 text-xs text-[#68708a]">
                        {point.title}
                      </p>
                    </li>
                  ))}
                </ul>
              )}

              {message.points &&
                message.points.length > 0 &&
                /limit|weakness|drawback|disadvantage/i.test(
                  message.question || ""
                ) && (
                  <p className="mt-3 rounded-2xl bg-amber-50 p-3 text-xs leading-5 text-amber-800">
                    Note: saved abstracts rarely list a paper's own
                    weaknesses. These points may be the problems the papers
                    try to solve. Check the Limitations or Discussion
                    section of each paper before using them.
                  </p>
                )}

              {(!message.points || message.points.length === 0) &&
                message.sources && message.sources.length > 0 && (
                <ul className="mt-3 border-t border-[#eeeaf7] pt-2 text-xs text-[#68708a]">
                  {message.sources.map((source) => (
                    <li key={source.number}>
                      [{source.number}] {source.title}
                    </li>
                  ))}
                </ul>
              )}
            </div>
          ))}

          {loading && (
            <div className="max-w-[85%] rounded-3xl bg-white p-4 text-[#68708a]">
              Thinking... (about 1 minute)
            </div>
          )}
        </div>

        <div className="mt-6 flex gap-3">
          <input
            value={input}
            onChange={(event) => setInput(event.target.value)}
            onKeyDown={(event) => {
              if (event.key === "Enter") send();
            }}
            maxLength={500}
            placeholder="Ask about your saved research..."
            className="flex-1 rounded-full bg-white px-5 py-3 text-sm text-[#3d4258] outline-none"
          />

          <button
            onClick={() => send()}
            disabled={loading || input.trim().length < 3}
            className="rounded-full bg-[#6d3df5] px-6 py-3 text-sm font-semibold text-white hover:bg-[#5b2fe0] disabled:opacity-50"
          >
            Ask
          </button>
        </div>

        <p className="mt-4 text-sm text-white/60">
          AI answers can be wrong. Check them against the original papers.
        </p>
      </div>
    </div>
  );
}
