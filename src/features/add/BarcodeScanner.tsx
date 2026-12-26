import { useEffect, useEffectEvent, useRef, useState, type FormEvent } from "react";
import { normalizeBarcode } from "../../domain/barcode";
import { createBarcodeReader } from "../../services/barcodeReader";
import { Button } from "../../ui/button";
import { Field } from "../../ui/fields";
import { Notice } from "../../ui/page";

const PAUSE_MS = 120;

// Missing on plain http, such as a phone opening the app over home Wi-Fi.
const hasCamera = () => typeof navigator.mediaDevices?.getUserMedia === "function";

function cameraProblem(error: unknown): string {
  const name = error instanceof Error ? error.name : "";
  if (name === "NotAllowedError") return "The camera is blocked for this app. Allow it in your browser's site settings, or type the number.";
  if (name === "NotFoundError" || name === "OverconstrainedError") return "No camera was found. Type the number instead.";
  return "The camera couldn't start. Another app may be using it. You can type the number instead.";
}

const stopCamera = (stream: MediaStream | undefined) => stream?.getTracks().forEach((track) => track.stop());

interface BarcodeScannerProps {
  /** Called with a checked number: 13 digits, or 8 for EAN-8. */
  onCode: (code: string) => void;
  onCancel: () => void;
}

export function BarcodeScanner({ onCode, onCancel }: BarcodeScannerProps) {
  const video = useRef<HTMLVideoElement>(null);
  const [attempt, setAttempt] = useState(0);
  const [ready, setReady] = useState(false);
  const [problem, setProblem] = useState(() =>
    hasCamera() ? "" : "This browser only allows the camera on a secure (https) address. Type the number instead.");
  const [typed, setTyped] = useState("");
  const [typedError, setTypedError] = useState("");
  const found = useEffectEvent(onCode);

  useEffect(() => {
    if (!hasCamera()) return;
    let stopped = false;
    let stream: MediaStream | undefined;
    let timer: ReturnType<typeof setTimeout> | undefined;

    const stop = () => {
      stopped = true;
      clearTimeout(timer);
      stopCamera(stream);
    };
    const fail = (message: string) => {
      if (stopped) return;
      stop();
      setProblem(message);
    };

    async function start(view: HTMLVideoElement) {
      // Loading the reader while the permission question is open saves time afterwards.
      const loading = createBarcodeReader();
      loading.catch(() => undefined);
      try {
        stream = await navigator.mediaDevices.getUserMedia({
          audio: false,
          video: { facingMode: { ideal: "environment" }, width: { ideal: 1280 }, height: { ideal: 720 } },
        });
        // Permission can arrive after the person has left this screen.
        if (stopped) return stopCamera(stream);
        for (const track of stream.getTracks()) track.onended = () => fail(cameraProblem(undefined));
        view.srcObject = stream;
        await view.play();
      } catch (error) {
        return fail(cameraProblem(error));
      }
      try {
        const reader = await loading;
        if (stopped) return;
        setReady(true);
        let previous: string | undefined;
        const look = async () => {
          const raw = await reader.read(view);
          if (stopped) return;
          const code = raw && normalizeBarcode(raw);
          // Two equal readings in a row, because a blurred one can pass the check digit by luck.
          if (code && code === previous) {
            stop();
            return found(code);
          }
          previous = code;
          timer = setTimeout(() => void look().catch(readerFailed), PAUSE_MS);
        };
        await look();
      } catch {
        readerFailed();
      }
    }
    const readerFailed = () => fail("The barcode reader couldn't load. Check your connection, or type the number.");

    if (video.current) void start(video.current);
    return stop;
  }, [attempt]);

  const retry = () => {
    setProblem("");
    setReady(false);
    setAttempt((n) => n + 1);
  };

  const submit = (event: FormEvent) => {
    event.preventDefault();
    const code = normalizeBarcode(typed);
    if (code) onCode(code);
    else setTypedError("That number isn't complete or has a wrong digit. Type every digit under the bars.");
  };

  return (
    <div className="grid gap-4">
      {problem ? (
        <Notice>
          <p role="alert">{problem}</p>
          {hasCamera() && <Button variant="quiet" className="-ml-5 mt-1" onClick={retry}>Try the camera again</Button>}
        </Notice>
      ) : (
        <div>
          <div className="relative aspect-4/3 overflow-hidden rounded-2xl bg-sunken">
            <video ref={video} muted playsInline aria-label="Camera view" className="size-full object-cover" />
            {ready && <div aria-hidden="true" className="absolute inset-x-8 inset-y-1/4 rounded-xl border-3 border-accent ring-2 ring-surface" />}
          </div>
          <p role="status" className="mt-2 text-center text-sm text-muted">
            {ready ? "Point the camera at the barcode." : "Starting the camera…"}
          </p>
        </div>
      )}
      <form onSubmit={submit} noValidate className="grid gap-3">
        <Field
          label="Barcode number"
          inputMode="numeric"
          maxLength={20}
          value={typed}
          onChange={(value) => {
            setTyped(value);
            setTypedError("");
          }}
          hint="The digits printed under the bars."
          error={typedError}
        />
        <Button type="submit" variant={problem ? "primary" : "secondary"}>Look up number</Button>
      </form>
      <Button variant="quiet" onClick={onCancel}>Cancel</Button>
    </div>
  );
}
