import { ComingSoon } from "@/components/coming-soon";
import { PageHeader } from "@/components/page-header";

export default function PlaygroundPage() {
  return (
    <>
      <PageHeader
        title="Playground"
        description="Chat with the support agent, grounded in your ingested documentation."
      />
      <ComingSoon>Chat interface coming next.</ComingSoon>
    </>
  );
}
