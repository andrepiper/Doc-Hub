import type { ReactNode } from "react";
import { Sidebar } from "./Sidebar";

interface LayoutProps {
  children: ReactNode;
  currentView: "home" | "knowledge" | "settings";
  onViewChange: (view: "home" | "knowledge" | "settings") => void;
}

export function Layout({ children, currentView, onViewChange }: LayoutProps) {
  return (
    <div className="flex h-screen w-full bg-gray-50 dark:bg-black text-foreground">
      <Sidebar currentView={currentView} onViewChange={onViewChange} />
      <main className="flex-1 overflow-hidden relative">
        {children}
      </main>
    </div>
  );
}
