import { useNavigate } from "react-router";
import { useTargets } from "../../app/useTargets";
import { useToday } from "../../app/useToday";
import { targets } from "../../data/repositories";
import { targetsFor } from "../../domain/nutrition";
import { Page, PageHeader } from "../../ui/page";
import { useToast } from "../../ui/toast";
import { TargetsForm } from "../onboarding/TargetsForm";

export function TargetsPage() {
  const today = useToday();
  const navigate = useNavigate();
  const showToast = useToast();
  const current = targetsFor(useTargets(), today);
  return (
    <Page>
      <PageHeader title="Edit targets" back={{ to: "/settings", label: "Settings" }} />
      <p className="-mt-3 mb-6 text-muted">Changes apply from today. Earlier days keep the targets they had.</p>
      <TargetsForm
        initial={current}
        submitLabel="Save targets"
        onSubmit={async (values) => {
          await targets.save({ ...values, effectiveFrom: today, isCustom: true });
          showToast({ message: "Targets saved" });
          void navigate("/settings", { replace: true });
        }}
      />
    </Page>
  );
}
