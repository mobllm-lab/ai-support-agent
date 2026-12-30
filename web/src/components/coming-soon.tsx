export function ComingSoon({ children }: { children: React.ReactNode }) {
  return (
    <div className="text-muted-foreground flex flex-1 items-center justify-center rounded-lg border border-dashed p-12 text-sm">
      {children}
    </div>
  );
}
