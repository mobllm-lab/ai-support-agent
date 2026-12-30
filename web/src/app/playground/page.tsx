import { Chat } from "@/components/chat";
import { PageHeader } from "@/components/page-header";

export default function PlaygroundPage() {
  return (
    <>
      <PageHeader
        title="Playground"
        description="Chat with the support agent, grounded in your ingested documentation."
      />
      <Chat />
    </>
  );
}
