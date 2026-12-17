"use client";

import { FormEvent, useCallback, useEffect, useMemo, useState } from "react";

type AcademicYear = {
  id: number;
  year_label: string;
  start_year: number;
  end_year: number;
  status: string;
};

type Dataset = {
  id: number;
  academic_year_id: number;
  academic_year: string;
  dataset_type: string;
  version: number;
  source_filename: string;
  row_count: number;
  status: string;
  uploaded_at: string;
  published_at: string | null;
  uploaded_by: string | null;
  imported: boolean;
  imported_opportunities: number;
  source_available: boolean;
};

type DatasetDetails = { dataset: Dataset; validation: Record<string, unknown> | null };
type Tab = "upload" | "datasets" | "years";

const ENDPOINT = "/api/stats_admin";
const MAX_BYTES = 4 * 1024 * 1024;

async function api(action: string, init?: RequestInit, query: Record<string, string> = {}) {
  const params = new URLSearchParams({ action, ...query });
  const response = await fetch(`${ENDPOINT}?${params}`, init);
  const payload = await response.json().catch(() => ({}));
  if (!response.ok) {
    const detail = payload.detail;
    throw new Error(typeof detail === "string" ? detail : JSON.stringify(detail ?? payload.error ?? "Request failed"));
  }
  return payload;
}

const panel = "rounded-2xl border border-neutral-200 bg-white p-5 shadow-sm";
const field = "w-full rounded-lg border border-neutral-300 bg-white px-3 py-2 text-sm text-neutral-900 outline-none focus:border-indigo-500 focus:ring-2 focus:ring-indigo-100";

export default function AdminStatistics() {
  const [tab, setTab] = useState<Tab>("upload");
  const [years, setYears] = useState<AcademicYear[]>([]);
  const [datasets, setDatasets] = useState<Dataset[]>([]);
  const [yearFilter, setYearFilter] = useState("all");
  const [selectedId, setSelectedId] = useState<number | null>(null);
  const [details, setDetails] = useState<DatasetDetails | null>(null);
  const [file, setFile] = useState<File | null>(null);
  const [previewRows, setPreviewRows] = useState<Record<string, unknown>[]>([]);
  const [datasetType, setDatasetType] = useState("placement");
  const [uploadYear, setUploadYear] = useState("");
  const [uploadedBy, setUploadedBy] = useState("");
  const [yearLabel, setYearLabel] = useState("");
  const [startYear, setStartYear] = useState(2026);
  const [endYear, setEndYear] = useState(2027);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const [validation, setValidation] = useState<Record<string, unknown> | null>(null);

  const refresh = useCallback(async () => {
    setError("");
    try {
      const [yearPayload, datasetPayload] = await Promise.all([
        api("years"),
        api("datasets", undefined, yearFilter === "all" ? {} : { academic_year_id: yearFilter }),
      ]);
      const nextYears = yearPayload.academic_years ?? [];
      setYears(nextYears);
      setDatasets(datasetPayload.datasets ?? []);
      if (!uploadYear && nextYears.length) setUploadYear(String(nextYears[0].id));
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not load statistics administration.");
    }
  }, [uploadYear, yearFilter]);

  useEffect(() => { void refresh(); }, [refresh]);

  useEffect(() => {
    if (selectedId === null) { setDetails(null); return; }
    let active = true;
    api("dataset", undefined, { dataset_id: String(selectedId) })
      .then((value) => { if (active) setDetails(value); })
      .catch((err) => { if (active) setError(err instanceof Error ? err.message : "Could not load dataset details."); });
    return () => { active = false; };
  }, [selectedId]);

  const filteredDatasets = useMemo(() => datasets, [datasets]);

  async function previewFile(nextFile: File | null) {
    setFile(nextFile);
    setPreviewRows([]);
    setValidation(null);
    setNotice("");
    setError("");
    if (!nextFile) return;
    if (nextFile.size > MAX_BYTES) {
      setError("Files must be 4 MiB or smaller.");
      return;
    }
    const data = new FormData();
    data.set("action", "preview");
    data.set("file", nextFile);
    setBusy(true);
    try {
      const result = await api("preview", { method: "POST", body: data });
      setPreviewRows(result.rows ?? []);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not preview this file.");
    } finally {
      setBusy(false);
    }
  }

  async function uploadFile(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!file || !uploadYear) { setError("Choose an academic year and file first."); return; }
    const data = new FormData();
    data.set("action", "upload");
    data.set("academic_year_id", uploadYear);
    data.set("dataset_type", datasetType);
    data.set("uploaded_by", uploadedBy);
    data.set("file", file);
    setBusy(true); setError(""); setNotice("");
    try {
      const result = await api("upload", { method: "POST", body: data });
      setValidation(result);
      setNotice(result.message ?? "Upload processed.");
      await refresh();
      setTab("datasets");
      setSelectedId(result.dataset?.id ?? null);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Upload failed.");
    } finally { setBusy(false); }
  }

  async function createYear(event: FormEvent<HTMLFormElement>) {
    event.preventDefault(); setBusy(true); setError(""); setNotice("");
    try {
      const result = await api("create-year", { method: "POST", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ year_label: yearLabel.trim(), start_year: startYear, end_year: endYear }) });
      setNotice(`Academic year ${result.academic_year.year_label} created.`);
      setYearLabel(""); await refresh();
    } catch (err) { setError(err instanceof Error ? err.message : "Could not create academic year."); }
    finally { setBusy(false); }
  }

  async function datasetAction(action: "import" | "publish" | "delete", datasetId: number) {
    if (action === "delete" && !window.confirm(`Delete failed dataset #${datasetId}? This cannot be undone.`)) return;
    setBusy(true); setError(""); setNotice("");
    try {
      const result = await api(action, { method: "POST", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ dataset_id: datasetId }) });
      setNotice(result.message ?? "Action completed.");
      await refresh();
      if (action === "delete") {
        setSelectedId(null);
        setDetails(null);
      } else {
        const updatedDetails = await api("dataset", undefined, { dataset_id: String(datasetId) });
        setDetails(updatedDetails);
        setSelectedId(datasetId);
      }
    } catch (err) { setError(err instanceof Error ? err.message : `Could not ${action} dataset.`); }
    finally { setBusy(false); }
  }

  const tabs: { id: Tab; label: string }[] = [
    { id: "upload", label: "Upload dataset" },
    { id: "datasets", label: "Manage datasets" },
    { id: "years", label: "Academic years" },
  ];

  return (
    <div className="mx-auto w-full max-w-7xl space-y-6 text-neutral-900">
      <header className="rounded-2xl bg-gradient-to-r from-neutral-950 via-indigo-950 to-cyan-950 p-6 text-white sm:p-8">
        <p className="text-xs font-bold uppercase tracking-[0.18em] text-indigo-200">Shyam Lal College · Placement Cell</p>
        <h1 className="mt-2 text-3xl font-bold tracking-tight sm:text-4xl">Statistics administration</h1>
        <p className="mt-2 max-w-3xl text-sm leading-6 text-slate-200">Upload, validate, import, and publish placement and internship datasets.</p>
      </header>

      <nav className="flex flex-wrap gap-2" aria-label="Statistics administration">
        {tabs.map((item) => <button key={item.id} type="button" onClick={() => setTab(item.id)}
          aria-current={tab === item.id ? "page" : undefined}
          className={`rounded-lg px-4 py-2 text-sm font-semibold ${tab === item.id ? "bg-indigo-700 text-white" : "border border-neutral-200 bg-white text-neutral-700 hover:bg-neutral-50"}`}>
          {item.label}
        </button>)}
        <button type="button" onClick={() => void refresh()} disabled={busy} className="ml-auto rounded-lg border border-neutral-300 bg-white px-4 py-2 text-sm font-medium hover:bg-neutral-50 disabled:opacity-50">↻ Refresh</button>
      </nav>

      {error && <div role="alert" className="rounded-xl border border-red-200 bg-red-50 p-4 text-sm text-red-800">{error}</div>}
      {notice && <div role="status" className="rounded-xl border border-emerald-200 bg-emerald-50 p-4 text-sm text-emerald-800">{notice}</div>}

      {tab === "upload" && <div className="grid gap-6 xl:grid-cols-[minmax(0,0.9fr)_minmax(0,1.1fr)]">
        <form onSubmit={uploadFile} className={`${panel} space-y-4`}>
          <div><h2 className="text-xl font-bold">Upload a source dataset</h2><p className="mt-1 text-sm text-neutral-600">CSV and Excel files are validated before import or publication.</p></div>
          <label className="block space-y-1.5 text-sm font-medium">Academic year
            <select className={field} value={uploadYear} onChange={(event) => setUploadYear(event.target.value)} required>
              <option value="">Choose a year</option>{years.map((year) => <option key={year.id} value={year.id}>{year.year_label} · {year.status}</option>)}
            </select>
          </label>
          <label className="block space-y-1.5 text-sm font-medium">Dataset type
            <select className={field} value={datasetType} onChange={(event) => setDatasetType(event.target.value)}>
              <option value="placement">Placement — student outcomes</option><option value="internship">Internship — student outcomes</option><option value="student_detail">Student details</option><option value="combined">Combined student dataset</option>
            </select>
          </label>
          <label className="block space-y-1.5 text-sm font-medium">Source file
            <input className={`${field} file:mr-3 file:rounded-md file:border-0 file:bg-indigo-50 file:px-3 file:py-1.5 file:font-semibold file:text-indigo-700`} type="file" accept=".csv,.xlsx,.xls" onChange={(event) => void previewFile(event.target.files?.[0] ?? null)} />
            <span className="block text-xs font-normal text-neutral-500">Maximum file size: 4 MiB. The source file is retained in Turso until import succeeds.</span>
          </label>
          <label className="block space-y-1.5 text-sm font-medium">Uploaded by (optional)
            <input className={field} value={uploadedBy} onChange={(event) => setUploadedBy(event.target.value)} placeholder="Placement Cell Admin" maxLength={120} />
          </label>
          <button className="w-full rounded-lg bg-indigo-700 px-4 py-2.5 text-sm font-semibold text-white hover:bg-indigo-800 disabled:opacity-50" disabled={busy || !file || !uploadYear}>
            {busy ? "Processing…" : "Upload and validate"}
          </button>
        </form>

        <div className="space-y-6">
          <section className={panel}>
            <div className="flex items-center justify-between gap-3"><div><h2 className="text-lg font-bold">File preview</h2><p className="mt-1 text-sm text-neutral-600">First 15 rows from the selected source file.</p></div>{file && <span className="shrink-0 rounded-full bg-neutral-100 px-3 py-1 text-xs text-neutral-600">{(file.size / 1024).toFixed(1)} KB</span>}</div>
            {!file ? <p className="mt-5 text-sm text-neutral-500">Choose a file to preview it before upload.</p> : previewRows.length ? <div className="mt-4 overflow-x-auto rounded-lg border border-neutral-200"><table className="min-w-full text-left text-xs"><thead className="bg-neutral-50"><tr>{Object.keys(previewRows[0]).map((column) => <th key={column} className="whitespace-nowrap px-3 py-2 font-semibold">{column}</th>)}</tr></thead><tbody>{previewRows.map((row, index) => <tr key={index} className="border-t border-neutral-100">{Object.keys(previewRows[0]).map((column) => <td key={column} className="max-w-64 truncate px-3 py-2">{String(row[column] ?? "")}</td>)}</tr>)}</tbody></table></div> : <p className="mt-5 text-sm text-neutral-500">{busy ? "Reading preview…" : "No preview rows were found."}</p>}
          </section>
          {validation && <section className={panel}><h2 className="text-lg font-bold">Latest validation result</h2><pre className="mt-3 max-h-80 overflow-auto rounded-lg bg-neutral-950 p-4 text-xs text-neutral-100">{JSON.stringify(validation, null, 2)}</pre></section>}
        </div>
      </div>}

      {tab === "datasets" && <div className="grid gap-6 xl:grid-cols-[minmax(0,1.1fr)_minmax(320px,0.9fr)]">
        <section className={`${panel} min-w-0`}>
          <div className="flex flex-wrap items-center justify-between gap-3"><div><h2 className="text-xl font-bold">Dataset registry</h2><p className="mt-1 text-sm text-neutral-600">Review validation and publication status.</p></div><select aria-label="Filter academic year" className={`${field} max-w-60`} value={yearFilter} onChange={(event) => setYearFilter(event.target.value)}><option value="all">All academic years</option>{years.map((year) => <option key={year.id} value={year.id}>{year.year_label}</option>)}</select></div>
          <div className="mt-4 overflow-x-auto rounded-lg border border-neutral-200"><table className="min-w-full text-left text-sm"><thead className="bg-neutral-50 text-xs uppercase tracking-wide text-neutral-500"><tr><th className="px-3 py-3">Dataset</th><th className="px-3 py-3">Year</th><th className="px-3 py-3">Rows</th><th className="px-3 py-3">Status</th></tr></thead><tbody>{filteredDatasets.map((item) => <tr key={item.id} onClick={() => setSelectedId(item.id)} className={`cursor-pointer border-t border-neutral-100 hover:bg-indigo-50 ${selectedId === item.id ? "bg-indigo-50" : ""}`}><td className="max-w-64 px-3 py-3"><span className="block truncate font-medium">{item.source_filename}</span><span className="text-xs text-neutral-500">{item.dataset_type} · v{item.version}</span></td><td className="whitespace-nowrap px-3 py-3">{item.academic_year}</td><td className="px-3 py-3">{item.row_count}</td><td className="px-3 py-3"><span className="rounded-full bg-neutral-100 px-2.5 py-1 text-xs font-medium">{item.status}</span></td></tr>)}{!filteredDatasets.length && <tr><td colSpan={4} className="px-3 py-8 text-center text-neutral-500">No datasets found.</td></tr>}</tbody></table></div>
        </section>
        <section className={`${panel} min-w-0`}>
          <h2 className="text-xl font-bold">Dataset details</h2>
          {!selectedId ? <p className="mt-3 text-sm text-neutral-500">Select a dataset to inspect its validation report and available actions.</p> : details ? <>
            <div className="mt-4 grid grid-cols-2 gap-3 text-sm"><div className="rounded-lg bg-neutral-50 p-3"><span className="block text-xs text-neutral-500">File</span><span className="break-all font-medium">{details.dataset.source_filename}</span></div><div className="rounded-lg bg-neutral-50 p-3"><span className="block text-xs text-neutral-500">Imported opportunities</span><span className="font-medium">{details.dataset.imported_opportunities}</span></div><div className="rounded-lg bg-neutral-50 p-3"><span className="block text-xs text-neutral-500">Uploaded by</span><span className="font-medium">{details.dataset.uploaded_by || "admin"}</span></div><div className="rounded-lg bg-neutral-50 p-3"><span className="block text-xs text-neutral-500">Source retained</span><span className="font-medium">{details.dataset.source_available ? "Yes" : "No"}</span></div></div>
            <div className="mt-4 flex flex-wrap gap-2">{details.dataset.status === "validated" && !details.dataset.imported && <button disabled={busy} onClick={() => void datasetAction("import", details.dataset.id)} className="rounded-lg bg-indigo-700 px-3 py-2 text-sm font-semibold text-white disabled:opacity-50">Import</button>}{details.dataset.status === "validated" && details.dataset.imported && <button disabled={busy} onClick={() => void datasetAction("publish", details.dataset.id)} className="rounded-lg bg-emerald-700 px-3 py-2 text-sm font-semibold text-white disabled:opacity-50">Publish</button>}{details.dataset.status === "failed" && <button disabled={busy} onClick={() => void datasetAction("delete", details.dataset.id)} className="rounded-lg border border-red-300 px-3 py-2 text-sm font-semibold text-red-700 disabled:opacity-50">Delete failed dataset</button>}</div>
            <h3 className="mt-5 font-semibold">Validation report</h3><pre className="mt-2 max-h-96 overflow-auto rounded-lg bg-neutral-950 p-4 text-xs text-neutral-100">{JSON.stringify(details.validation ?? { message: "No validation report available" }, null, 2)}</pre>
          </> : <p className="mt-3 text-sm text-neutral-500">Loading dataset details…</p>}
        </section>
      </div>}

      {tab === "years" && <div className="grid gap-6 lg:grid-cols-[minmax(0,0.8fr)_minmax(0,1.2fr)]">
        <form onSubmit={createYear} className={`${panel} space-y-4`}><div><h2 className="text-xl font-bold">Add academic year</h2><p className="mt-1 text-sm text-neutral-600">The end year must be exactly one greater than the start year.</p></div>
          <label className="block space-y-1.5 text-sm font-medium">Year label<input className={field} value={yearLabel} onChange={(event) => setYearLabel(event.target.value)} placeholder="2026-27" required maxLength={20} /></label>
          <div className="grid grid-cols-2 gap-3"><label className="block space-y-1.5 text-sm font-medium">Start year<input className={field} type="number" min={2000} max={2200} value={startYear} onChange={(event) => setStartYear(Number(event.target.value))} required /></label><label className="block space-y-1.5 text-sm font-medium">End year<input className={field} type="number" min={2001} max={2201} value={endYear} onChange={(event) => setEndYear(Number(event.target.value))} required /></label></div>
          <button disabled={busy} className="rounded-lg bg-indigo-700 px-4 py-2.5 text-sm font-semibold text-white disabled:opacity-50">Create academic year</button>
        </form>
        <section className={panel}><h2 className="text-xl font-bold">Academic years</h2><div className="mt-4 overflow-x-auto rounded-lg border border-neutral-200"><table className="min-w-full text-left text-sm"><thead className="bg-neutral-50 text-xs uppercase text-neutral-500"><tr><th className="px-3 py-3">Year</th><th className="px-3 py-3">Range</th><th className="px-3 py-3">Status</th></tr></thead><tbody>{years.map((year) => <tr key={year.id} className="border-t border-neutral-100"><td className="px-3 py-3 font-medium">{year.year_label}</td><td className="px-3 py-3">{year.start_year}–{year.end_year}</td><td className="px-3 py-3">{year.status}</td></tr>)}{!years.length && <tr><td colSpan={3} className="px-3 py-8 text-center text-neutral-500">No academic years configured.</td></tr>}</tbody></table></div></section>
      </div>}
    </div>
  );
}
