import { useEffect, useId, useState } from "react";
import { useLocation, useSearchParams } from "react-router";
import { MAX_TEXT, type AiStatus, type Estimate } from "../../../shared/estimate";
import { NO_SERVER } from "../../app/config";
import { useToday } from "../../app/useToday";
import { meals, preferences, profiles } from "../../data/repositories";
import { addDays, ageOn, isLocalDate, relativeDay, slotForTime, toLocalTime } from "../../domain/dates";
import { ADULT_AGE } from "../../domain/energy";
import { HISTORY_DAYS, recentCorrections } from "../../domain/suggestions";
import { SLOTS } from "../../domain/types";
import { ApiFailure, getStatus, requestEstimate } from "../../services/estimates";
import { preparePhoto, type PreparedPhoto } from "../../services/photo";
import { Button } from "../../ui/button";
import { Segmented } from "../../ui/fields";
import { Icon } from "../../ui/icons";
import { Notice, Page, PageHeader } from "../../ui/page";
import { PhotoButton } from "../../ui/PhotoButton";
import { formsFromEstimate, type FoodForm } from "../meal/form";
import { SLOT_LABEL } from "../meal/labels";
import { homeFor, MealEditor } from "../meal/MealEditor";
import { FoodFinder } from "./FoodFinder";
import { collect } from "./handoff";
import { LogAgain } from "./LogAgain";
import { AccessCode, AiKey, Consent, Failed, Working } from "./stages";

/** What is being estimated. The photo is kept until the meal is saved or abandoned. */
interface Input {
  file?: Blob | undefined;
  prepared?: PreparedPhoto | undefined;
  text: string;
}

type Stage =
  | { kind: "start" }
  | { kind: "typing"; input: Input; food?: FoodForm }
  | { kind: "finding"; scan: boolean; query: string }
  | { kind: "working"; input: Input }
  | { kind: "consent"; input: Input; provider: string }
  | { kind: "code"; input: Input; message: string }
  | { kind: "failed"; input: Input; message: string; retryable: boolean }
  | { kind: "review"; input: Input; estimate: Estimate; demo: boolean };

/** Runs one estimate and says which screen comes next. */
async function estimate(input: Input, today: string, signal: AbortSignal): Promise<Stage> {
  let ready = input;
  const failed = (message: string, retryable: boolean): Stage => ({ kind: "failed", input: ready, message, retryable });
  try {
    if (input.file && !input.prepared) {
      try {
        ready = { ...input, prepared: await preparePhoto(input.file) };
      } catch {
        return { kind: "failed", input: { text: input.text }, message: "This photo couldn't be opened. Try a JPEG or PNG, or take a new one.", retryable: false };
      }
    }
    const status = await getStatus(signal);
    const demo = status.provider === "demo";
    const code = await preferences.accessCode();
    if (!demo) {
      const profile = await profiles.get();
      if (profile && ageOn(profile.birthDate, today) < ADULT_AGE) {
        return failed("AI estimates are only for people aged 18 or older.", false);
      }
      if ((await preferences.consent()) !== status.providerName) return { kind: "consent", input: ready, provider: status.providerName };
      if (status.needsCode && !code) {
        return {
          kind: "code",
          input: ready,
          message: NO_SERVER ? "Google's AI estimates your food. It needs a key, which is free." : "Estimates on this server are protected by a code.",
        };
      }
    }
    const history = await meals.between(addDays(today, -HISTORY_DAYS), today);
    const result = await requestEstimate(
      { photo: ready.prepared?.base64, text: ready.text, corrections: recentCorrections(history) },
      code,
      signal,
    );
    if (result.items.length === 0) return failed("No food was found. Add a few words about it, or try a clearer photo.", false);
    return { kind: "review", input: ready, estimate: result, demo };
  } catch (error) {
    if (error instanceof ApiFailure) {
      if (NO_SERVER && error.code === "SETUP_REQUIRED") {
        return { kind: "code", input: ready, message: "Google didn't accept the request. Check your key. A new one can take a minute to start working." };
      }
      if (error.code === "CODE_REQUIRED") return { kind: "code", input: ready, message: error.message };
      return failed(error.message, error.retryable);
    }
    return failed("The estimate didn't work.", true);
  }
}

export function AddPage() {
  const today = useToday();
  const [params] = useSearchParams();
  const requested = params.get("date");
  const localDate = isLocalDate(requested) && requested < today ? requested : today;
  const { state } = useLocation() as { state: { photo?: string } | null };

  const [slot, setSlot] = useState(() => slotForTime(toLocalTime(new Date())));
  const [text, setText] = useState("");
  const [stage, setStage] = useState<Stage>(() => {
    const file = collect(state?.photo);
    return file ? { kind: "working", input: { file, text: "" } } : { kind: "start" };
  });

  useEffect(() => {
    if (stage.kind !== "working") return;
    // Leaving or cancelling aborts the request, and a late answer is ignored.
    const controller = new AbortController();
    void estimate(stage.input, today, controller.signal).then((next) => {
      if (!controller.signal.aborted) setStage(next);
    });
    return () => controller.abort();
  }, [stage, today]);

  const start = () => setStage({ kind: "start" });
  const run = (input: Input) => setStage({ kind: "working", input });

  if (stage.kind === "start") {
    return (
      <Start
        {...{ today, localDate, slot, setSlot, text, setText }}
        onPhoto={(file) => run({ file, text: text.trim() })}
        onEstimate={() => run({ text: text.trim() })}
        onType={() => setStage({ kind: "typing", input: { text } })}
        onFind={(scan) => setStage({ kind: "finding", scan, query: scan ? "" : text.trim() })}
      />
    );
  }

  if (stage.kind === "finding") {
    return (
      <FoodFinder
        initialQuery={stage.query}
        startScanning={stage.scan}
        onFood={(food) => setStage({ kind: "typing", input: { text }, food })}
        onCancel={start}
      />
    );
  }

  const { input } = stage;
  const photo = input.prepared?.blob;
  const type = () => setStage({ kind: "typing", input });
  switch (stage.kind) {
    case "working":
      return <Working photo={photo ?? input.file} onCancel={start} />;
    case "consent":
      return (
        <Consent
          provider={stage.provider}
          onAgree={() => void preferences.setConsent(stage.provider).then(() => run(input))}
          onType={type}
          onBack={start}
        />
      );
    case "code": {
      const submit = (code: string) => void preferences.setAccessCode(code).then(() => run(input));
      return NO_SERVER ? (
        <AiKey message={stage.message} photo={photo} onSubmit={submit} onType={type} onBack={start} />
      ) : (
        <AccessCode message={stage.message} onSubmit={submit} onBack={start} />
      );
    }
    case "failed":
      return <Failed photo={photo} message={stage.message} onRetry={stage.retryable ? () => run(input) : undefined} onType={type} onBack={start} />;
    case "typing":
      return <MealEditor draft={{ localDate, slot, photo, ...(stage.food && { foods: [stage.food] }) }} />;
    case "review": {
      const source = stage.demo ? "demo" : photo ? "ai_photo" : "ai_text";
      return (
        <MealEditor
          draft={{ localDate, slot, photo, foods: formsFromEstimate(stage.estimate, source), estimate: { questions: stage.estimate.questions, source } }}
          onAddDetail={(detail) => run({ ...input, text: [input.text, detail].filter(Boolean).join(". ").slice(0, MAX_TEXT) })}
        />
      );
    }
  }
}

interface StartProps {
  today: string;
  localDate: string;
  slot: (typeof SLOTS)[number];
  setSlot: (slot: (typeof SLOTS)[number]) => void;
  text: string;
  setText: (text: string) => void;
  onPhoto: (file: File) => void;
  onEstimate: () => void;
  onType: () => void;
  onFind: (scan: boolean) => void;
}

function Start({ today, localDate, slot, setSlot, text, setText, onPhoto, onEstimate, onType, onFind }: StartProps) {
  const id = useId();
  const [status, setStatus] = useState<AiStatus>();
  useEffect(() => {
    const controller = new AbortController();
    // Only decides whether to show the demo note, so a failure can be ignored here.
    getStatus(controller.signal).then(setStatus, () => undefined);
    return () => controller.abort();
  }, []);

  return (
    <Page>
      <PageHeader title="Add a meal" back={{ to: homeFor(localDate, today), label: "Diary" }} />
      <div className="grid gap-6">
        <Segmented
          legend={`Add to ${relativeDay(localDate, today)}`}
          options={SLOTS.map((value) => ({ value, label: SLOT_LABEL[value] }))}
          value={slot}
          onChange={setSlot}
        />
        <div className="grid gap-3">
          <div className="grid grid-cols-3 gap-2">
            <PhotoButton camera variant="primary" className="flex-col gap-1! px-2! py-3" onPhoto={onPhoto}>
              <Icon name="camera" className="size-5" />
              Camera
            </PhotoButton>
            <PhotoButton className="flex-col gap-1! px-2! py-3" onPhoto={onPhoto}>
              <Icon name="image" className="size-5" />
              Photos
            </PhotoButton>
            <Button variant="secondary" className="flex-col gap-1! px-2! py-3" onClick={() => onFind(true)}>
              <Icon name="barcode" className="size-5" />
              Barcode
            </Button>
          </div>
          <div>
            <label htmlFor={id} className="mb-1 block text-sm font-medium">Or say what you ate</label>
            <textarea
              id={id}
              rows={2}
              maxLength={MAX_TEXT}
              placeholder="Two eggs and toast with butter"
              value={text}
              onChange={(event) => setText(event.target.value)}
              className="block w-full rounded-xl border border-control bg-surface px-3 py-2.5 text-base placeholder:text-muted"
            />
          </div>
          {text.trim() && <Button onClick={onEstimate}>Estimate this</Button>}
          {status?.provider === "demo" && (
            <Notice><strong>Demo mode.</strong> Estimates return the same sample foods until an AI key is added.</Notice>
          )}
        </div>
        <LogAgain {...{ localDate, today, slot }} query={text} />
        <div className="grid gap-2">
          <Button variant="secondary" onClick={() => onFind(false)}>
            <Icon name="search" className="size-5" />
            Search foods
          </Button>
          <Button variant="secondary" onClick={onType}>
            <Icon name="pencil" className="size-5" />
            Type the numbers
          </Button>
        </div>
      </div>
    </Page>
  );
}
