import { ComingSoon } from "@/components/coming-soon";
import { PageHeader } from "@/components/page-header";

export default function AboutPage() {
  return (
    <>
      <PageHeader
        title="About"
        description="Architecture, stack and technical choices behind this project."
      />
      <ComingSoon>Project details coming soon.</ComingSoon>
    </>
  );
}
