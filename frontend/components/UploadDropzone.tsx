"use client";

import { useCallback, useRef, useState } from "react";

const ACCEPTED_TYPES = ["image/png", "image/jpeg", "application/pdf"];
const ACCEPTED_EXTENSIONS = [".png", ".jpg", ".jpeg", ".pdf"];
const MAX_SIZE_MB = 20;

interface Props {
  disabled: boolean;
  onFile: (file: File) => void;
  onValidationError: (message: string) => void;
}

export default function UploadDropzone({ disabled, onFile, onValidationError }: Props) {
  const [dragging, setDragging] = useState(false);
  const inputRef = useRef<HTMLInputElement>(null);

  const validateAndSubmit = useCallback(
    (file: File) => {
      const name = file.name.toLowerCase();
      const typeOk =
        ACCEPTED_TYPES.includes(file.type) || ACCEPTED_EXTENSIONS.some((ext) => name.endsWith(ext));
      if (!typeOk) {
        onValidationError("Unsupported file type. Please upload a PNG, JPG or PDF drawing.");
        return;
      }
      if (file.size > MAX_SIZE_MB * 1024 * 1024) {
        onValidationError(`File is too large (${(file.size / 1024 / 1024).toFixed(1)} MB). Limit is ${MAX_SIZE_MB} MB.`);
        return;
      }
      if (file.size === 0) {
        onValidationError("The selected file is empty.");
        return;
      }
      onFile(file);
    },
    [onFile, onValidationError],
  );

  return (
    <div
      role="button"
      tabIndex={0}
      aria-disabled={disabled}
      onClick={() => !disabled && inputRef.current?.click()}
      onKeyDown={(e) => e.key === "Enter" && !disabled && inputRef.current?.click()}
      onDragOver={(e) => {
        e.preventDefault();
        if (!disabled) setDragging(true);
      }}
      onDragLeave={() => setDragging(false)}
      onDrop={(e) => {
        e.preventDefault();
        setDragging(false);
        if (disabled) return;
        const file = e.dataTransfer.files?.[0];
        if (file) validateAndSubmit(file);
      }}
      className={`flex min-h-52 cursor-pointer flex-col items-center justify-center rounded-xl border-2 border-dashed p-8 text-center transition-colors ${
        dragging
          ? "border-sky-500 bg-sky-50"
          : "border-slate-300 bg-white hover:border-sky-400 hover:bg-slate-50"
      } ${disabled ? "pointer-events-none opacity-60" : ""}`}
    >
      <svg className="mb-3 h-10 w-10 text-slate-400" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={1.5}>
        <path strokeLinecap="round" strokeLinejoin="round" d="M3 16.5v2.25A2.25 2.25 0 005.25 21h13.5A2.25 2.25 0 0021 18.75V16.5m-13.5-9L12 3m0 0l4.5 4.5M12 3v13.5" />
      </svg>
      <p className="font-medium text-slate-700">Drag &amp; drop an isometric drawing here</p>
      <p className="mt-1 text-sm text-slate-500">or click to browse — PNG, JPG or PDF, one drawing per upload, max {MAX_SIZE_MB} MB</p>
      <input
        ref={inputRef}
        type="file"
        accept={[...ACCEPTED_TYPES, ...ACCEPTED_EXTENSIONS].join(",")}
        className="hidden"
        onChange={(e) => {
          const file = e.target.files?.[0];
          if (file) validateAndSubmit(file);
          e.target.value = "";
        }}
      />
    </div>
  );
}
