"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import { ApiError, fetchHealth, pollJob, uploadDrawing } from "@/lib/api";
import type { JobResponse, JobStage } from "@/lib/types";
import UploadDropzone from "@/components/UploadDropzone";
import ProcessingPanel from "@/components/ProcessingPanel";
import ResultsView from "@/components/ResultsView";

type Phase =
  | { kind: "idle" }
  | { kind: "uploading"; progress: number }
  | { kind: "processing" }
  | { kind: "done"; job: JobResponse }
  | { kind: "error"; message: string };

export default function Home() {
  const [phase, setPhase] = useState<Phase>({ kind: "idle" });
  const [stage, setStage] = useState<JobStage | null>(null);
  const [file, setFile] = useState<File | null>(null);
  const [previewUrl, setPreviewUrl] = useState<string | null>(null);
  const [provider, setProvider] = useState<"gemini" | "mock" | null>(null);
  const runId = useRef(0);

  useEffect(() => {
    fetchHealth().then((health) => setProvider(health?.provider ?? null));
  }, []);

  const reset = useCallback(() => {
    runId.current += 1;
    if (previewUrl) URL.revokeObjectURL(previewUrl);
    setFile(null);
    setPreviewUrl(null);
    setStage(null);
    setPhase({ kind: "idle" });
  }, [previewUrl]);

  const handleFile = useCallback(async (selected: File) => {
    const run = ++runId.current;
    setFile(selected);
    setPreviewUrl((old) => {
      if (old) URL.revokeObjectURL(old);
      return URL.createObjectURL(selected);
    });
    setStage(null);
    setPhase({ kind: "uploading", progress: 0 });
    try {
      const { job_id } = await uploadDrawing(selected, (fraction) => {
        if (runId.current === run) setPhase({ kind: "uploading", progress: fraction });
      });
      if (runId.current !== run) return;
      setPhase({ kind: "processing" });
      const job = await pollJob(job_id, () => runId.current !== run, (update) => {
        if (runId.current === run) setStage(update.stage);
      });
      if (runId.current !== run) return;
      if (job.status === "error") {
        setPhase({ kind: "error", message: job.error ?? "Processing failed." });
      } else {
        setPhase({ kind: "done", job });
      }
    } catch (err) {
      if (runId.current !== run) return;
      if (err instanceof ApiError && err.message === "cancelled") return;
      setPhase({ kind: "error", message: err instanceof Error ? err.message : "Something went wrong." });
    }
  }, []);

  return (
    <div className="mx-auto max-w-7xl px-6 py-8">
      <header className="mb-8 flex flex-wrap items-end justify-between gap-3 border-b border-slate-300 pb-4">
        <div>
          <div className="flex items-center gap-3">
            <h1 className="text-2xl font-bold tracking-tight">
              Iso<span className="text-sky-700">MTO</span>
            </h1>
            <ProviderChip provider={provider} />
          </div>
          <p className="mt-1 text-sm text-slate-600">
            Upload one piping isometric drawing (PNG, JPG or PDF) and get an automated Material Take-Off.
          </p>
        </div>
        {phase.kind === "done" && (
          <button
            onClick={reset}
            className="rounded-md border border-slate-300 bg-white px-4 py-2 text-sm font-medium hover:bg-slate-50"
          >
            New drawing
          </button>
        )}
      </header>

      {phase.kind !== "done" && (
        <UploadDropzone
          disabled={phase.kind === "uploading" || phase.kind === "processing"}
          onFile={handleFile}
          onValidationError={(message) => setPhase({ kind: "error", message })}
        />
      )}

      {(phase.kind === "uploading" || phase.kind === "processing") && (
        <ProcessingPanel
          phase={phase.kind}
          progress={phase.kind === "uploading" ? phase.progress : 1}
          filename={file?.name ?? "drawing"}
          stage={stage}
          provider={provider}
        />
      )}

      {phase.kind === "error" && (
        <div className="mt-6 rounded-lg border border-red-300 bg-red-50 p-4">
          <p className="font-semibold text-red-800">Could not process the drawing</p>
          <p className="mt-1 text-sm text-red-700">{phase.message}</p>
          <button
            onClick={reset}
            className="mt-3 rounded-md border border-red-300 bg-white px-3 py-1.5 text-sm font-medium text-red-800 hover:bg-red-100"
          >
            Try again
          </button>
        </div>
      )}

      {phase.kind === "done" && phase.job.result && (
        <ResultsView job={phase.job} previewUrl={previewUrl} fileType={file?.type ?? ""} />
      )}
    </div>
  );
}

function ProviderChip({ provider }: { provider: "gemini" | "mock" | null }) {
  if (provider !== "mock") return null;
  return (
    <span className="inline-flex items-center gap-1.5 rounded-full border border-amber-300 bg-amber-50 px-2.5 py-0.5 text-xs font-semibold text-amber-700">
      <span className="h-1.5 w-1.5 rounded-full bg-amber-500" />
      Mock mode — no API key
    </span>
  );
}
