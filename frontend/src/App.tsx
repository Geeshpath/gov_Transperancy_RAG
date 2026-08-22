import { Routes, Route } from "react-router-dom";
import { AppShell } from "@/components/layout/AppShell";
import { ChatPage } from "@/pages/ChatPage";
import { DocumentSearchPage } from "@/pages/DocumentSearchPage";
import { DocumentDetailPage } from "@/pages/DocumentDetailPage";
import { AdminIngestionPage } from "@/pages/AdminIngestionPage";
import { MetricsPage } from "@/pages/MetricsPage";

export default function App() {
  return (
    <AppShell>
      <Routes>
        <Route path="/" element={<ChatPage />} />
        <Route path="/documents" element={<DocumentSearchPage />} />
        <Route path="/documents/:id" element={<DocumentDetailPage />} />
        <Route path="/admin/ingestion" element={<AdminIngestionPage />} />
        <Route path="/metrics" element={<MetricsPage />} />
      </Routes>
    </AppShell>
  );
}
