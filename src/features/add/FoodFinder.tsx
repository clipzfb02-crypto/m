import { useEffect, useEffectEvent, useState } from "react";
import { MAX_QUERY } from "../../../shared/foods";
import { ApiFailure } from "../../services/estimates";
import { lookUpProduct } from "../../services/foods";
import { Button } from "../../ui/button";
import { Field } from "../../ui/fields";
import { Icon } from "../../ui/icons";
import { Page, PageHeader } from "../../ui/page";
import { formFromDatabase, type FoodForm } from "../meal/form";
import { BarcodeScanner } from "./BarcodeScanner";
import { FoodSearch } from "./FoodSearch";

type Step = { kind: "search" } | { kind: "scan" } | { kind: "lookup"; code: string } | { kind: "failed"; code: string; message: string; retryable: boolean };

interface Props {
  initialQuery?: string;
  startScanning?: boolean;
  onFood: (food: FoodForm) => void;
  onCancel: () => void;
}

/** Finds one food by name or barcode in the public food databases. */
export function FoodFinder({ initialQuery = "", startScanning = false, onFood, onCancel }: Props) {
  const [query, setQuery] = useState(initialQuery.slice(0, MAX_QUERY));
  const [step, setStep] = useState<Step>({ kind: startScanning ? "scan" : "search" });

  if (step.kind === "scan") {
    return (
      <Page>
        <PageHeader title="Scan a barcode" />
        <BarcodeScanner
          onCode={(code) => setStep({ kind: "lookup", code })}
          onCancel={startScanning ? onCancel : () => setStep({ kind: "search" })}
        />
      </Page>
    );
  }
  if (step.kind === "lookup") {
    return (
      <Lookup
        code={step.code}
        onFood={onFood}
        onFailed={(message, retryable) => setStep({ kind: "failed", code: step.code, message, retryable })}
        onCancel={onCancel}
      />
    );
  }
  if (step.kind === "failed") {
    return (
      <Page>
        <PageHeader title={step.retryable ? "That didn't work" : "Product not found"} />
        <div className="grid gap-5">
          <p role="alert">{step.message}</p>
          <div className="grid gap-2">
            {step.retryable && <Button onClick={() => setStep({ kind: "lookup", code: step.code })}>Try again</Button>}
            <Button variant={step.retryable ? "secondary" : "primary"} onClick={() => setStep({ kind: "scan" })}>Scan another barcode</Button>
            <Button variant="secondary" onClick={() => setStep({ kind: "search" })}>Search by name</Button>
            <Button variant="quiet" onClick={onCancel}>Cancel</Button>
          </div>
        </div>
      </Page>
    );
  }
  return (
    <Page>
      <PageHeader title="Find a food" />
      <div className="grid gap-5">
        <Field label="Food name" placeholder="Greek yogurt" maxLength={MAX_QUERY} value={query} onChange={setQuery} />
        <FoodSearch query={query} onPick={(food) => onFood(formFromDatabase({ hasCalories: true, food }))} />
        <Button variant="secondary" onClick={() => setStep({ kind: "scan" })}>
          <Icon name="barcode" className="size-5" />
          Scan a barcode
        </Button>
        <Button variant="quiet" onClick={onCancel}>Cancel</Button>
      </div>
    </Page>
  );
}

interface LookupProps {
  code: string;
  onFood: (food: FoodForm) => void;
  onFailed: (message: string, retryable: boolean) => void;
  onCancel: () => void;
}

function Lookup({ code, onFood, onFailed, onCancel }: LookupProps) {
  const found = useEffectEvent(onFood);
  const failed = useEffectEvent(onFailed);
  useEffect(() => {
    const controller = new AbortController();
    lookUpProduct(code, controller.signal).then(
      (result) => !controller.signal.aborted && found(formFromDatabase(result)),
      (error: unknown) => {
        if (controller.signal.aborted) return;
        if (error instanceof ApiFailure) failed(error.message, error.retryable);
        else failed("The lookup didn't work. Try again.", true);
      },
    );
    return () => controller.abort();
  }, [code]);
  return (
    <Page>
      <PageHeader title="Looking it up…" />
      <div className="grid gap-5">
        <p role="status" className="text-muted tabular-nums">Barcode {code}</p>
        <Button variant="secondary" onClick={onCancel}>Cancel</Button>
      </div>
    </Page>
  );
}
