import type { PaperStatus } from "@/types";

const STATUS_CONFIG: Record<
  PaperStatus,
  { label: string; className: string; dot: string }
> = {
  uploaded: {
    label: "Uploaded",
    className: "badge badge-uploaded",
    dot: "#f59e0b",
  },
  processing: {
    label: "Processing",
    className: "badge badge-processing",
    dot: "#60a5fa",
  },
  ready: {
    label: "Ready",
    className: "badge badge-ready",
    dot: "#34d399",
  },
  failed: {
    label: "Failed",
    className: "badge badge-failed",
    dot: "#f87171",
  },
};

interface Props {
  status: PaperStatus;
}

export function StatusBadge({ status }: Props) {
  const config = STATUS_CONFIG[status] ?? STATUS_CONFIG.uploaded;
  const isProcessing = status === "processing";

  return (
    <span className={config.className}>
      <span
        style={{
          width: 6,
          height: 6,
          borderRadius: "50%",
          background: config.dot,
          display: "inline-block",
          flexShrink: 0,
        }}
        className={isProcessing ? "animate-pulse-dot" : undefined}
      />
      {config.label}
    </span>
  );
}
