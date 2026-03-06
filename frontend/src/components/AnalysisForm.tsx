import React, { useState } from "react";

import { api } from "../api/client";
import type { ChatSession } from "../pages/Dashboard";

type Props = {
  session: ChatSession;
  onAnalyzed: () => Promise<void> | void;
};

export function AnalysisForm({ session, onAnalyzed }: Props) {
  const [patientName, setPatientName] = useState("");
  const [age, setAge] = useState<number | "">("");
  const [gender, setGender] = useState("Male");
  const [file, setFile] = useState<File | null>(null);
  const [reportText, setReportText] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const handleUpload = async () => {
    if (!file && !reportText.trim()) {
      setError("Please upload a PDF or paste report text.");
      return;
    }
    setError(null);
    setLoading(true);
    try {
      if (file) {
        const formData = new FormData();
        formData.append("file", file);
        await api.post(`/sessions/${session.id}/upload-report`, formData);
      } else if (reportText.trim()) {
        await api.post(`/sessions/${session.id}/set-report-text`, {
          report_text: reportText
        });
      }
    } catch (err) {
      setError("Failed to process report. Please check the file and try again.");
      console.error(err);
    } finally {
      setLoading(false);
    }
  };

  const handleAnalyze = async () => {
    if (!patientName || age === "" || !gender) {
      setError("Please fill in all patient details.");
      return;
    }
    setError(null);
    setLoading(true);
    try {
      await handleUpload();
      await api.post(`/sessions/${session.id}/analyze`, {
        patient_name: patientName,
        age: typeof age === "number" ? age : Number(age),
        gender
      });
      await onAnalyzed();
    } catch (err) {
      setError("Analysis failed. Please try again.");
      console.error(err);
    } finally {
      setLoading(false);
    }
  };

  return (
    <section className="panel">
      <h2>New Analysis</h2>
      <div className="analysis-grid">
        <div className="analysis-section">
          <h3>Report</h3>
          <label className="file-label">
            Upload blood report PDF
            <input
              type="file"
              accept="application/pdf"
              onChange={(e) => {
                const f = e.target.files?.[0] ?? null;
                setFile(f);
              }}
            />
          </label>
          <p className="muted">or paste report text:</p>
          <textarea
            rows={6}
            value={reportText}
            onChange={(e) => setReportText(e.target.value)}
            placeholder="Paste extracted report text here..."
          />
        </div>
        <div className="analysis-section">
          <h3>Patient details</h3>
          <label>
            Patient name
            <input
              type="text"
              value={patientName}
              onChange={(e) => setPatientName(e.target.value)}
            />
          </label>
          <label>
            Age
            <input
              type="number"
              min={0}
              max={120}
              value={age}
              onChange={(e) => setAge(e.target.value === "" ? "" : Number(e.target.value))}
            />
          </label>
          <label>
            Gender
            <select value={gender} onChange={(e) => setGender(e.target.value)}>
              <option value="Male">Male</option>
              <option value="Female">Female</option>
              <option value="Other">Other</option>
            </select>
          </label>
          {error && <p className="error-text">{error}</p>}
          <button type="button" onClick={handleAnalyze} disabled={loading}>
            {loading ? "Analyzing..." : "Analyze Report"}
          </button>
        </div>
      </div>
    </section>
  );
}

