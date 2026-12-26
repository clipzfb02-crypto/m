import { useRef, type ReactNode } from "react";
import { Button } from "./button";

interface Props {
  /** Opens the camera directly on phones, instead of the photo library. */
  camera?: boolean;
  label?: string;
  variant?: "primary" | "secondary";
  className?: string;
  onPhoto: (file: File) => void;
  children: ReactNode;
}

export function PhotoButton({ camera = false, label, variant = "secondary", className = "", onPhoto, children }: Props) {
  const input = useRef<HTMLInputElement>(null);
  return (
    <>
      <Button variant={variant} className={className} aria-label={label} onClick={() => input.current?.click()}>
        {children}
      </Button>
      <input
        ref={input}
        type="file"
        accept="image/*"
        hidden
        data-camera={camera}
        {...(camera && { capture: "environment" as const })}
        onChange={(event) => {
          const file = event.target.files?.[0];
          // Clearing it lets the same photo be chosen again.
          event.target.value = "";
          if (file) onPhoto(file);
        }}
      />
    </>
  );
}
