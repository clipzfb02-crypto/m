/** True when the app was opened from the home screen. */
const isInstalled = () =>
  window.matchMedia("(display-mode: standalone)").matches || (navigator as { standalone?: boolean }).standalone === true;

export function InstallHelp() {
  if (isInstalled()) return null;
  return (
    <details className="mt-3">
      <summary className="flex min-h-12 cursor-pointer items-center justify-center rounded-xl px-4 text-center font-semibold text-accent hover:bg-accent-soft">
        Put this app on your phone
      </summary>
      <div className="mt-2 grid gap-3">
        <p>It's free, opens like any other app and works offline.</p>
        <ul className="list-disc space-y-2 pl-5">
          <li><strong>iPhone:</strong> open this page in Safari, tap Share, then <strong>Add to Home Screen</strong>.</li>
          <li><strong>Android:</strong> open this page in Chrome, tap the menu, then <strong>Add to Home screen</strong>.</li>
        </ul>
        <p className="text-sm text-muted">
          On an iPhone, the home screen app starts with its own empty diary. If you already logged meals in Safari, save a backup and restore it there.
        </p>
      </div>
    </details>
  );
}
