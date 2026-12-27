import { useEffect, useState } from "react";
import { Button } from "../../ui/button";
import { Field } from "../../ui/fields";
import { Page, PageHeader } from "../../ui/page";
import { BlobImage } from "../../ui/photo";

const Preview = ({ photo }: { photo: Blob | undefined }) =>
  photo ? <BlobImage blob={photo} alt="Your meal" className="aspect-[4/3] w-full rounded-2xl" /> : null;

export function Working({ photo, onCancel }: { photo: Blob | undefined; onCancel: () => void }) {
  const [slow, setSlow] = useState(false);
  useEffect(() => {
    const timer = setTimeout(() => setSlow(true), 8000);
    return () => clearTimeout(timer);
  }, []);
  return (
    <Page>
      <PageHeader title="Estimating…" />
      <div className="grid gap-5">
        <Preview photo={photo} />
        <p role="status" className="text-muted">
          {slow ? "Still working. This can take up to 40 seconds." : "Finding each food and its portion."}
        </p>
        <Button variant="secondary" onClick={onCancel}>Cancel</Button>
      </div>
    </Page>
  );
}

interface FailedProps {
  photo: Blob | undefined;
  message: string;
  onRetry: (() => void) | undefined;
  onType: () => void;
  onBack: () => void;
}

export function Failed({ photo, message, onRetry, onType, onBack }: FailedProps) {
  return (
    <Page>
      <PageHeader title="No estimate this time" />
      <div className="grid gap-5">
        <Preview photo={photo} />
        <p role="alert">{message}{photo && " Your photo is still here."}</p>
        <div className="grid gap-2">
          {onRetry && <Button onClick={onRetry}>Try again</Button>}
          <Button variant={onRetry ? "secondary" : "primary"} onClick={onType}>Type the numbers</Button>
          <Button variant="quiet" onClick={onBack}>Start over</Button>
        </div>
      </div>
    </Page>
  );
}

interface ConsentProps {
  provider: string;
  onAgree: () => void;
  onType: () => void;
  onBack: () => void;
}

export function Consent({ provider, onAgree, onType, onBack }: ConsentProps) {
  return (
    <Page>
      <PageHeader title={`Send this to ${provider}?`} />
      <div className="grid gap-5">
        <ul className="list-disc space-y-2 pl-5">
          <li>Your photo or description is sent to {provider} to estimate the food. Names and amounts of foods you corrected before go with it.</li>
          <li>On its free plan, {provider} may use what you send to improve its products, and people there may see it.</li>
          <li>Location and other hidden photo details are removed first. Keep faces and documents out of the picture.</li>
          <li>You need to be 18 or older.</li>
        </ul>
        <div className="grid gap-2">
          <Button onClick={onAgree}>I'm 18 or older and I agree</Button>
          <Button variant="secondary" onClick={onType}>Type the numbers instead</Button>
          <Button variant="quiet" onClick={onBack}>Go back</Button>
        </div>
        <p className="text-sm text-muted">You can change this in Settings.</p>
      </div>
    </Page>
  );
}

interface CodeProps {
  message: string;
  onSubmit: (code: string) => void;
  onBack: () => void;
}

export function AccessCode({ message, onSubmit, onBack }: CodeProps) {
  const [code, setCode] = useState("");
  return (
    <Page>
      <PageHeader title="Access code" />
      <form
        className="grid gap-5"
        onSubmit={(event) => {
          event.preventDefault();
          if (code.trim()) onSubmit(code.trim());
        }}
      >
        <p role="alert">{message}</p>
        <Field label="Access code" type="password" value={code} onChange={setCode} hint="The code chosen when the server was set up. It is saved on this device." />
        <div className="grid gap-2">
          <Button type="submit" disabled={!code.trim()}>Continue</Button>
          <Button variant="quiet" onClick={onBack}>Go back</Button>
        </div>
      </form>
    </Page>
  );
}

const KEY_PAGE = "https://aistudio.google.com/api-keys";

interface KeyProps {
  message: string;
  photo: Blob | undefined;
  onSubmit: (key: string) => void;
  onType: () => void;
  onBack: () => void;
}

/** On a website without a server, each person brings their own free key. */
export function AiKey({ message, photo, onSubmit, onType, onBack }: KeyProps) {
  const [key, setKey] = useState("");
  return (
    <Page>
      <PageHeader title="Add your free AI key" />
      <form
        className="grid gap-5"
        onSubmit={(event) => {
          event.preventDefault();
          if (key.trim()) onSubmit(key.trim());
        }}
      >
        <p role="alert">{message}{photo && " Your photo is still here."}</p>
        <ol className="list-decimal space-y-2 pl-5">
          <li>
            Open <a href={KEY_PAGE} target="_blank" rel="noreferrer" className="font-semibold text-accent underline">Google AI Studio</a> and sign in.
          </li>
          <li>Create an API key and copy it. Leave billing off, so it stays free.</li>
          <li>Paste it here. You only do this once.</li>
        </ol>
        <Field
          label="Google AI key"
          type="password"
          value={key}
          onChange={setKey}
          hint="Saved only on this device, and sent only to Google. It isn't part of backups."
          autoCapitalize="none"
          spellCheck={false}
        />
        <div className="grid gap-2">
          <Button type="submit" disabled={!key.trim()}>Continue</Button>
          <Button variant="secondary" onClick={onType}>Type the numbers instead</Button>
          <Button variant="quiet" onClick={onBack}>Go back</Button>
        </div>
      </form>
    </Page>
  );
}
