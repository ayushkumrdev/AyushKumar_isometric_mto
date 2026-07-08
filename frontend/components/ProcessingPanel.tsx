"use client";

import { useEffect, useState } from "react";
import type { JobStage } from "@/lib/types";

interface Props {
  phase: "uploading" | "processing";
  progress: number;
  filename: string;
  stage: JobStage | null;
  provider: "gemini" | "mock" | null;
}

type StepState = "done" | "active" | "pending";

const STAGE_ORDER: JobStage[] = ["preprocess", "evidence", "extract", "validate"];

export default function ProcessingPanel({ phase, progress, filename, stage, provider }: Props) {
  const [elapsed, setElapsed] = useState(0);

  useEffect(() => {
    const started = Date.now();
    const timer = setInterval(() => setElapsed(Math.floor((Date.now() - started) / 1000)), 1000);
    return () => clearInterval(timer);
  }, []);

  const uploading = phase === "uploading";
  const stageIndex = stage ? STAGE_ORDER.indexOf(stage) : -1;

  const stateFor = (step: JobStage): StepState => {
    if (uploading) return "pending";
    const index = STAGE_ORDER.indexOf(step);
    if (stageIndex === -1) return index === 0 ? "active" : "pending";
    if (index < stageIndex) return "done";
    if (index === stageIndex) return "active";
    return "pending";
  };

  const extractLabel =
    provider === "mock"
      ? "Generating sample MTO (mock pipeline — no API key configured)"
      : "AI extraction — Gemini reconciles the image with the OCR/CV evidence";

  const steps: { label: string; state: StepState; detail?: string }[] = [
    {
      label: `Uploading ${filename}`,
      state: uploading ? "active" : "done",
      detail: uploading ? `${Math.round(progress * 100)}%` : undefined,
    },
    { label: "Normalizing drawing (PDF render, resize)", state: stateFor("preprocess") },
    { label: "OCR transcript + symbol scan (RapidOCR, OpenCV)", state: stateFor("evidence") },
    {
      label: extractLabel,
      state: stateFor("extract"),
      detail: stateFor("extract") === "active" ? `${elapsed}s` : undefined,
    },
    { label: "Validating, cross-checking lengths, deriving consumables", state: stateFor("validate") },
  ];

  return (
    <div className="mt-6 rounded-xl border border-slate-200 bg-white p-6 shadow-sm">
      <div className="mb-4 flex items-center justify-between">
        <p className="font-semibold text-slate-800">Processing drawing</p>
        <span className="text-xs tabular-nums text-slate-400">{elapsed}s elapsed</span>
      </div>

      {uploading && (
        <div className="mb-5 h-1.5 w-full overflow-hidden rounded-full bg-slate-100">
          <div
            className="h-full rounded-full bg-sky-600 transition-all duration-300"
            style={{ width: `${Math.round(progress * 100)}%` }}
          />
        </div>
      )}

      <ol className="space-y-3">
        {steps.map((step) => (
          <li key={step.label} className="flex items-center gap-3">
            <StepIcon state={step.state} />
            <span
              className={`text-sm ${
                step.state === "active"
                  ? "font-medium text-slate-800"
                  : step.state === "done"
                    ? "text-slate-500"
                    : "text-slate-400"
              }`}
            >
              {step.label}
            </span>
            {step.detail && <span className="ml-auto text-xs tabular-nums text-slate-400">{step.detail}</span>}
          </li>
        ))}
      </ol>

      <p className="mt-5 text-xs text-slate-400">
        AI extraction usually takes 10–60 seconds; dense or scanned drawings can take longer.
      </p>
    </div>
  );
}

function StepIcon({ state }: { state: StepState }) {
  if (state === "done") {
    return (
      <span className="flex h-5 w-5 items-center justify-center rounded-full bg-emerald-100">
        <svg className="h-3 w-3 text-emerald-600" viewBox="0 0 12 12" fill="none">
          <path d="M2 6l3 3 5-6" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" />
        </svg>
      </span>
    );
  }
  if (state === "active") {
    return (
      <span className="flex h-5 w-5 items-center justify-center">
        <span className="h-4 w-4 animate-spin rounded-full border-2 border-sky-600 border-t-transparent" />
      </span>
    );
  }
  return (
    <span className="flex h-5 w-5 items-center justify-center">
      <span className="h-2 w-2 rounded-full bg-slate-300" />
    </span>
  );
}
