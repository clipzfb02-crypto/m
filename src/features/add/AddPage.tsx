import { useEffect, useId, useState } from "react";
import { useLocation, useSearchParams } from "react-router";
import { MAX_TEXT, type AiStatus, type Estimate } from "../../../shared/estimate";
import { useToday } from "../../app/useToday";
import { meals, preferences, profiles } from "../../data/repositories";
import { addDays, ageOn, isLocalDate, relativeDay, slotForTime, toLocalTime } from "../../domain/dates";
import { ADULT_AGE } from "../../domain/energy";
import { HISTORY_DAYS, recentCorrections } from "../../domain/suggestions";
import { SLOTS } from "../../domain/types";
import { EstimateFailure, getStatus, requestEstimate } from "../../services/estimates";
import { preparePhoto, type PreparedPhoto } from "../../services/photo";
import { Button } from "../../ui/button";
import { Segmented } from "../../ui/fields";
import { Icon } from "../../ui/icons";
import { Notice, Page, PageHeader } from "../../ui/page";
import { PhotoButton } from "../../ui/PhotoButton";
import { formsFromEstimate } from "../meal/form";
import { SLOT_LABEL } from "../meal/labels";
import { homeFor, MealEditor } from "../meal/MealEditor";
import { collect } from "./handoff";
import { LogAgain } from "./LogAgain";
import { AccessCode, Consent, Failed, Working } from "./stages";

/** What is being estimated. The photo is kept until the meal is saved or abandoned. */
interface Input {
  file?: Blob | undefined;
  prepared?: PreparedPhoto | undefined;
  text: string;
}

type Stage =
  | { kind: "start" }
  | { kind: "typing"; input: Input }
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
      if (status.needsCode && !code) return { kind: "code", input: ready, message: "Estimates on this server are protected by a code." };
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
    if (error instanceof EstimateFailure) {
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
    case "code":
      return <AccessCode message={stage.message} onSubmit={(code) => void preferences.setAccessCode(code).then(() => run(input))} onBack={start} />;
    case "failed":
      return <Failed photo={photo} message={stage.message} onRetry={stage.retryable ? () => run(input) : undefined} onType={type} onBack={start} />;
    case "typing":
      return <MealEditor draft={{ localDate, slot, photo }} />;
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
}

function Start({ today, localDate, slot, setSlot, text, setText, onPhoto, onEstimate, onType }: StartProps) {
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
          <div className="grid grid-cols-2 gap-3">
            <PhotoButton camera variant="primary" onPhoto={onPhoto}>
              <Icon name="camera" className="size-5" />
              Camera
            </PhotoButton>
            <PhotoButton onPhoto={onPhoto}>
              <Icon name="image" className="size-5" />
              Photos
            </PhotoButton>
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
        <Button variant="secondary" onClick={onType}>Type the numbers</Button>
      </div>
    </Page>
  );
}
