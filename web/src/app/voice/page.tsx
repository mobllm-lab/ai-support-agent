import { ComingSoon } from "@/components/coming-soon";
import { PageHeader } from "@/components/page-header";

export default function VoicePage() {
  return (
    <>
      <PageHeader
        title="Voice"
        description="Talk to the agent out loud, without typing."
      />
      <ComingSoon>Voice agent coming soon.</ComingSoon>
    </>
  );
}
