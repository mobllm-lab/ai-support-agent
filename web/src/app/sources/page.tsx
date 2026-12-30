import { ComingSoon } from "@/components/coming-soon";
import { PageHeader } from "@/components/page-header";

export default function SourcesPage() {
  return (
    <>
      <PageHeader
        title="Sources"
        description="Pick a documentation site from its llms.txt, ingest it and follow the progress."
      />
      <ComingSoon>Source ingestion coming soon.</ComingSoon>
    </>
  );
}
