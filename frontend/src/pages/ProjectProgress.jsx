import { useEffect, useState } from "react";
import { useParams } from "react-router-dom";
import Navbar from "../components/Navbar";
import {
  getProjectProgress,
  addProjectTask,
  setProjectTaskDone,
  deleteProjectTask,
} from "../services/api";

export default function ProjectProgress() {
  const { projectId } = useParams();

  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [newTasks, setNewTasks] = useState({});

  async function load() {
    try {
      setError("");

      const result = await getProjectProgress(projectId);

      if (!result.success) {
        throw new Error(result.message || "Failed to load progress.");
      }

      setData(result);
    } catch (err) {
      console.error(err);
      setError(err.message || "Something went wrong.");
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    load();
  }, [projectId]);

  async function run(action) {
    try {
      setError("");
      await action();
      await load();
    } catch (err) {
      console.error(err);
      setError(err.message || "Something went wrong.");
    }
  }

  function addTask(phase) {
    const title = (newTasks[phase] || "").trim();

    if (title.length < 2) return;

    setNewTasks((current) => ({ ...current, [phase]: "" }));
    run(() => addProjectTask(projectId, phase, title));
  }

  return (
    <div className="min-h-screen bg-[#241044] print:bg-white">
      <div className="print:hidden">
        <Navbar />
      </div>

      <div className="mx-auto max-w-5xl px-6 py-10">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <h1 className="text-3xl font-bold text-white print:text-black">
            Project Progress
          </h1>

          {data && (
            <button
              onClick={() => window.print()}
              className="rounded-full bg-[#6d3df5] px-5 py-2 text-sm font-semibold text-white hover:bg-[#5b2fe0] print:hidden"
            >
              Print / Save as PDF
            </button>
          )}
        </div>

        {data && (
          <p className="mt-2 text-white/70 print:text-black">
            {data.project_title}
          </p>
        )}

        {loading && <p className="mt-6 text-white">Loading...</p>}

        {error && (
          <div className="mt-6 rounded-2xl bg-red-100 p-4 text-red-700">
            {error}
          </div>
        )}

        {data && (
          <>
            <div className="mt-6 rounded-3xl bg-white p-6">
              <div className="flex items-center justify-between">
                <h2 className="text-lg font-bold text-[#2b2145]">
                  Overall progress
                </h2>
                <span className="text-2xl font-bold text-[#6d3df5]">
                  {data.overall_percent}%
                </span>
              </div>

              <div className="mt-3 h-3 w-full rounded-full bg-[#eeeaf7]">
                <div
                  className="h-3 rounded-full bg-[#6d3df5]"
                  style={{ width: `${data.overall_percent}%` }}
                />
              </div>
            </div>

            <div className="mt-6 grid gap-5 md:grid-cols-2">
              {data.phases.map((phase) => (
                <div key={phase.name} className="rounded-3xl bg-white p-6">
                  <div className="flex items-center justify-between">
                    <h3 className="text-lg font-bold text-[#2b2145]">
                      {phase.name}
                    </h3>
                    <span className="text-sm font-semibold text-[#6d3df5]">
                      {phase.done}/{phase.total} · {phase.percent}%
                    </span>
                  </div>

                  <div className="mt-2 h-2 w-full rounded-full bg-[#eeeaf7]">
                    <div
                      className="h-2 rounded-full bg-[#6d3df5]"
                      style={{ width: `${phase.percent}%` }}
                    />
                  </div>

                  {phase.automatic && (
                    <p className="mt-2 text-xs text-[#68708a]">
                      Updates automatically as you use InnovaAI.
                    </p>
                  )}

                  <ul className="mt-4 space-y-2">
                    {phase.tasks.map((task, index) => (
                      <li
                        key={task.id ?? `auto-${index}`}
                        className="flex items-center justify-between gap-3 text-sm text-[#3d4258]"
                      >
                        <label className="flex items-center gap-2">
                          <input
                            type="checkbox"
                            checked={task.done}
                            disabled={phase.automatic}
                            onChange={(event) =>
                              run(() =>
                                setProjectTaskDone(
                                  projectId,
                                  task.id,
                                  event.target.checked
                                )
                              )
                            }
                          />
                          <span
                            className={
                              task.done ? "text-[#8a8fa3] line-through" : ""
                            }
                          >
                            {task.title}
                          </span>
                        </label>

                        {!phase.automatic && (
                          <button
                            onClick={() =>
                              run(() =>
                                deleteProjectTask(projectId, task.id)
                              )
                            }
                            className="text-xs text-red-500 hover:text-red-700 print:hidden"
                            title="Delete task"
                          >
                            ✕
                          </button>
                        )}
                      </li>
                    ))}
                  </ul>

                  {!phase.automatic && (
                    <div className="mt-4 flex gap-2 print:hidden">
                      <input
                        value={newTasks[phase.name] || ""}
                        onChange={(event) =>
                          setNewTasks((current) => ({
                            ...current,
                            [phase.name]: event.target.value,
                          }))
                        }
                        onKeyDown={(event) => {
                          if (event.key === "Enter") addTask(phase.name);
                        }}
                        maxLength={120}
                        placeholder="Add a task..."
                        className="flex-1 rounded-full bg-[#f3f0fb] px-4 py-2 text-sm text-[#3d4258] outline-none"
                      />

                      <button
                        onClick={() => addTask(phase.name)}
                        className="rounded-full bg-[#6d3df5] px-4 py-2 text-sm font-semibold text-white hover:bg-[#5b2fe0]"
                      >
                        Add
                      </button>
                    </div>
                  )}
                </div>
              ))}
            </div>
          </>
        )}
      </div>
    </div>
  );
}
