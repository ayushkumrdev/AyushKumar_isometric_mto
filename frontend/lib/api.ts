import type { JobResponse } from "./types";

export const API_BASE = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";

export class ApiError extends Error {}

function messageFromDetail(detail: unknown): string {
  if (typeof detail === "string") return detail;
  if (detail && typeof detail === "object" && "message" in detail) {
    return String((detail as { message: unknown }).message);
  }
  return "Request failed";
}

export function uploadDrawing(
  file: File,
  onProgress: (fraction: number) => void,
): Promise<{ job_id: string }> {
  return new Promise((resolve, reject) => {
    const xhr = new XMLHttpRequest();
    xhr.open("POST", `${API_BASE}/api/upload`);
    xhr.responseType = "json";
    xhr.upload.onprogress = (event) => {
      if (event.lengthComputable) onProgress(event.loaded / event.total);
    };
    xhr.onload = () => {
      if (xhr.status >= 200 && xhr.status < 300) {
        resolve(xhr.response as { job_id: string });
      } else {
        reject(new ApiError(messageFromDetail(xhr.response?.detail)));
      }
    };
    xhr.onerror = () => reject(new ApiError("Could not reach the backend. Is it running on " + API_BASE + "?"));
    xhr.ontimeout = () => reject(new ApiError("Upload timed out."));

    const form = new FormData();
    form.append("file", file);
    xhr.send(form);
  });
}

export async function fetchJob(jobId: string): Promise<JobResponse> {
  const response = await fetch(`${API_BASE}/api/mto/${jobId}`);
  const body = await response.json();
  if (!response.ok) throw new ApiError(messageFromDetail(body?.detail));
  return body as JobResponse;
}

export async function pollJob(
  jobId: string,
  isCancelled: () => boolean,
  onUpdate?: (job: JobResponse) => void,
  intervalMs = 1500,
): Promise<JobResponse> {
  for (;;) {
    const job = await fetchJob(jobId);
    if (job.status === "done" || job.status === "error") return job;
    onUpdate?.(job);
    await new Promise((r) => setTimeout(r, intervalMs));
    if (isCancelled()) throw new ApiError("cancelled");
  }
}

export function csvUrl(jobId: string): string {
  return `${API_BASE}/api/mto/${jobId}/csv`;
}

export function xlsxUrl(jobId: string): string {
  return `${API_BASE}/api/mto/${jobId}/xlsx`;
}

export function processedImageUrl(jobId: string): string {
  return `${API_BASE}/api/mto/${jobId}/image`;
}

export async function fetchHealth(): Promise<{ status: string; provider: "gemini" | "mock" } | null> {
  try {
    const response = await fetch(`${API_BASE}/api/health`);
    if (!response.ok) return null;
    return await response.json();
  } catch {
    return null;
  }
}
