import { createHash } from "node:crypto";
import { NextResponse } from "next/server";
import * as XLSX from "xlsx";
import { statsDb } from "@/lib/db-statistics";
import { verifyAdminSession } from "@/lib/admin-session";

export const runtime = "nodejs";
export const dynamic = "force-dynamic";

const MAX_BYTES = 4 * 1024 * 1024;
const TYPES = new Set(["placement", "internship", "student_detail", "combined"]);
const ALIASES: Record<string, string[]> = {
  s_no: ["s no", "s. no.", "serial no", "serial number", "sr no", "sr. no."],
  name: ["name", "student name", "student_name"],
  email: ["email", "e-mail", "e-mail id", "email id", "email address"],
  contact_no: ["contact", "contact no", "contact no.", "mobile", "mobile no", "phone", "phone number"],
  roll_no: ["roll no", "roll no.", "roll number", "roll_number", "university roll no"],
  gender: ["gender", "sex"],
  category: ["category", "reservation category"],
  course: ["course", "programme", "program", "degree"],
  batch: ["batch", "academic batch", "session"],
  profile: ["profile", "job profile", "designation", "role"],
  company_name: ["company", "company name", "organization", "organisation", "employer"],
  stipend_package: ["stipend", "package", "stipend/package", "stipend / package", "stipend pay package", "stipend / pay package", "stipend package", "pay package", "ctc", "salary"],
  date_of_selection: ["date of selection", "selection date", "date selected"],
  date_of_circulation_of_drive: ["date of circulation of drive", "drive date", "date of drive"],
  offer_letter: ["offer letter", "offer letter status"],
  verification_link: ["verification link", "evidence link", "proof link"],
  ip_type: ["i/p", "ip", "internship/placement", "type", "opportunity type"],
};
const HEADER_ANCHORS = new Set(["name", "roll_no", "gender", "course", "company_name", "ip_type"]);

type Row = Record<string, string | null>;
type Canonical = {
  students: Array<Record<string, unknown>>;
  courses: Array<Record<string, unknown>>;
  companies: Array<Record<string, unknown>>;
  opportunities: Array<Record<string, unknown>>;
};
type Prepared = { rows: Row[]; canonical: Canonical; errors: string[]; warnings: string[]; rawRows: number; rawColumns: number; headerRow: number; duplicateRows: number };

const json = (body: unknown, status = 200) => NextResponse.json(body, { status });
const number = (value: unknown) => Number(value ?? 0);
const rowObject = (rows: unknown[]) => rows as Array<Record<string, unknown>>;
const valueText = (value: unknown) => value === null || value === undefined || String(value).trim() === "" ? null : String(value).trim();
const dbText = (value: unknown): string | null => value === null || value === undefined ? null : String(value);
const dbNumber = (value: unknown): number | null => typeof value === "number" && Number.isFinite(value) ? value : null;
const normHeader = (value: unknown) => String(value ?? "").trim().toLowerCase().replace(/[^a-z0-9]+/g, " ").trim().replace(/\s+/g, " ");

let tablesReady: Promise<void> | undefined;
async function ensureTables() {
  tablesReady ??= (async () => {
    await statsDb.execute(`CREATE TABLE IF NOT EXISTS dataset_source_files (dataset_id INTEGER PRIMARY KEY, file_bytes BLOB NOT NULL, file_size INTEGER NOT NULL, sha256 TEXT NOT NULL, content_type TEXT, created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP, FOREIGN KEY(dataset_id) REFERENCES datasets(id) ON DELETE CASCADE)`);
    await statsDb.execute(`CREATE TABLE IF NOT EXISTS dataset_validation_reports (id INTEGER PRIMARY KEY AUTOINCREMENT, dataset_id INTEGER NOT NULL, rows_count INTEGER NOT NULL DEFAULT 0, columns_count INTEGER NOT NULL DEFAULT 0, duplicate_rows INTEGER NOT NULL DEFAULT 0, error_count INTEGER NOT NULL DEFAULT 0, warning_count INTEGER NOT NULL DEFAULT 0, validation_status TEXT NOT NULL, report_json TEXT, created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP, FOREIGN KEY(dataset_id) REFERENCES datasets(id) ON DELETE CASCADE)`);
    await statsDb.execute(`CREATE TABLE IF NOT EXISTS dataset_publish_history (id INTEGER PRIMARY KEY AUTOINCREMENT, dataset_id INTEGER NOT NULL, published_by TEXT NOT NULL DEFAULT 'admin', published_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP, FOREIGN KEY(dataset_id) REFERENCES datasets(id) ON DELETE CASCADE)`);
  })().catch((error) => { tablesReady = undefined; throw error; });
  return tablesReady;
}

async function authorized(request: Request) {
  const token = request.headers.get("cookie")?.split(";").map((part) => part.trim()).find((part) => part.startsWith("admin_auth="))?.slice("admin_auth=".length);
  return verifyAdminSession(token ? decodeURIComponent(token) : undefined);
}

function parseWorkbook(bytes: Uint8Array): { grid: unknown[][]; rawRows: number; rawColumns: number; headerRow: number; rows: Row[] } {
  const workbook = XLSX.read(Buffer.from(bytes), { type: "buffer", cellDates: true });
  const sheet = workbook.Sheets[workbook.SheetNames[0]];
  if (!sheet) throw new Error("The uploaded workbook has no sheets.");
  const grid = XLSX.utils.sheet_to_json(sheet, { header: 1, raw: false, defval: null, blankrows: false }) as unknown[][];
  if (!grid.length) throw new Error("The uploaded file is empty.");
  const rawColumns = Math.max(0, ...grid.map((row) => row.length));
  let headerRow = -1;
  let best = 0;
  for (let i = 0; i < Math.min(grid.length, 100); i++) {
    const mapped = new Set(grid[i].map((cell) => {
      const clean = normHeader(cell);
      for (const [canonical, aliases] of Object.entries(ALIASES)) {
        if (aliases.some((alias) => normHeader(alias) === clean)) return canonical;
      }
      return clean.replace(/\s/g, "_");
    }));
    const score = [...HEADER_ANCHORS].filter((anchor) => mapped.has(anchor)).length;
    if (score > best) { best = score; headerRow = i; }
  }
  if (headerRow < 0 || best < 3) throw new Error("Could not reliably detect the header row. Include at least three recognizable columns such as Name, Course, Roll No, Gender, or Company Name.");
  const headers = grid[headerRow].map((cell, index) => {
    const clean = normHeader(cell);
    let key = clean.replace(/\s/g, "_") || `unnamed_${index}`;
    for (const [canonical, aliases] of Object.entries(ALIASES)) {
      if (aliases.some((alias) => normHeader(alias) === clean)) { key = canonical; break; }
    }
    return key;
  });
  const rows = grid.slice(headerRow + 1).map((cells) => Object.fromEntries(headers.map((header, index) => [header, valueText(cells[index])])))
    .filter((row) => Object.values(row).some((value) => value !== null));
  if (!rows.length) throw new Error("No data rows were found below the header.");
  return { grid, rawRows: grid.length, rawColumns, headerRow, rows };
}

function normalizeCourse(value: string | null) {
  if (!value) return null;
  const text = value.trim().replace(/&/g, " and ").replace(/\s+/g, " ");
  const compact = text.toLowerCase().replace(/[^a-z0-9+]/g, "");
  if (compact.startsWith("bcom")) {
    if (compact.includes("hons") || compact === "bcomh" || compact.endsWith("h")) return "B.Com (Hons)";
    if (compact === "bcom" || compact.includes("prog")) return "B.Com (Programme)";
  }
  if (["ba", "bap", "baprog", "baprogramme"].includes(compact)) return "B.A. (Programme)";
  if (compact.includes("baecohons") || compact.includes("baeconomicsh") || compact === "ecohons") return "B.A. (Hons) Economics";
  return text;
}

function parseFinancial(value: string | null) {
  if (!value) return { min: null as number | null, max: null as number | null, period: null as string | null };
  let text = value.toLowerCase().replace(/[₹,]/g, "").replace(/rs\.?/g, "").replace(/\s+/g, " ").trim();
  if (["unpaid", "un-paid", "no stipend", "nil", "none"].includes(text)) return { min: 0, max: 0, period: "unpaid" };
  let period: string | null = null;
  if (/\b(pm|per month|monthly|month)\b/.test(text)) { period = "monthly"; text = text.replace(/\b(pm|per month|monthly|month)\b/g, "").trim(); }
  else if (/\b(pa|per annum|per year|annual|yearly)\b/.test(text)) { period = "annual"; text = text.replace(/\b(pa|per annum|per year|annual|yearly)\b/g, "").trim(); }
  const lpa = text.match(/^([\d.]+)\s*(lpa|lac|lakh)$/);
  if (lpa) return { min: Number(lpa[1]) * 100000, max: Number(lpa[1]) * 100000, period: "annual" };
  const range = text.match(/^(\d+(?:\.\d+)?)\s*(k)?\s*[-–]\s*(\d+(?:\.\d+)?)\s*(k)?$/i);
  if (range) {
    let low = Number(range[1]); let high = Number(range[3]);
    if (range[2] || (!range[2] && range[4] && low < 1000)) low *= 1000;
    if (range[4] || (!range[4] && range[2] && high < 1000)) high *= 1000;
    return { min: low, max: high, period };
  }
  const single = text.match(/^([\d.]+)\s*(k)?$/i);
  if (single) { const amount = Number(single[1]) * (single[2] ? 1000 : 1); return { min: amount, max: amount, period }; }
  return { min: null, max: null, period };
}

const months: Record<string, number> = { jan: 1, january: 1, feb: 2, february: 2, feburary: 2, mar: 3, march: 3, apr: 4, april: 4, may: 5, jun: 6, june: 6, jul: 7, july: 7, aug: 8, august: 8, sep: 9, sept: 9, september: 9, oct: 10, october: 10, nov: 11, november: 11, dec: 12, december: 12 };
function parseDate(value: string | null, yearLabel: string): string | null {
  if (!value) return null;
  const text = value.toLowerCase().replace(/(\d{1,2})(st|nd|rd|th)/g, "$1").replace(/feburary/g, "february").replace(/,/g, " ").replace(/\s+/g, " ").trim();
  const iso = text.match(/^(\d{4})[-/](\d{1,2})[-/](\d{1,2})$/);
  const dmy = text.match(/^(\d{1,2})[-/](\d{1,2})[-/](\d{2,4})$/);
  let date: Date | null = null;
  if (iso) date = new Date(Date.UTC(Number(iso[1]), Number(iso[2]) - 1, Number(iso[3])));
  else if (dmy) { let y = Number(dmy[3]); if (y < 100) y += y < 50 ? 2000 : 1900; date = new Date(Date.UTC(y, Number(dmy[2]) - 1, Number(dmy[1]))); }
  else {
    const parsed = Date.parse(value);
    if (Number.isFinite(parsed) && /\d{4}/.test(value)) date = new Date(parsed);
  }
  if (!date) {
    const dayMonth = text.match(/^(\d{1,2})\s+([a-z]+)$/);
    const academic = yearLabel.match(/(\d{4})\s*[-/]\s*(\d{2}|\d{4})/);
    if (dayMonth && academic && months[dayMonth[2]]) {
      const start = Number(academic[1]); let end = Number(academic[2]); if (academic[2].length === 2) end += Math.floor(start / 100) * 100;
      const month = months[dayMonth[2]]; date = new Date(Date.UTC(month >= 7 ? start : end, month - 1, Number(dayMonth[1])));
    }
  }
  if (!date || Number.isNaN(date.getTime())) return null;
  return date.toISOString().slice(0, 10);
}

function prepareDataset(inputRows: Row[], datasetType: string, yearLabel: string, rawRows: number, rawColumns: number, headerRow: number): Prepared {
  const rows = inputRows.map((original) => {
    const row = { ...original };
    if (row.course) row.course = normalizeCourse(row.course);
    if (row.company_name) {
      const aliases: Record<string, string> = { "zielhoch": "Zeilhoch", "countryedu": "Country edu", "onit services": "Onit Services" };
      row.company_name = aliases[row.company_name.toLowerCase().replace(/\s+/g, " ")] ?? row.company_name;
    }
    return row;
  });
  const errors: string[] = [];
  const warnings: string[] = [];
  for (const required of ["name", "course"]) if (!rows.some((row) => Object.hasOwn(row, required))) errors.push(`Required column missing: ${required}`);
  for (const required of ["name", "course"]) {
    const missing = rows.filter((row) => !row[required]).length;
    if (missing) warnings.push(`${required}: ${missing} missing values.`);
  }
  if (datasetType === "combined") {
    if (!rows.some((row) => Object.hasOwn(row, "ip_type"))) errors.push("Combined dataset requires an opportunity type column such as I/P.");
    const invalid = [...new Set(rows.map((row) => row.ip_type?.toLowerCase()).filter((type) => type && !["internship", "placement"].includes(type)))];
    if (invalid.length) errors.push(`Invalid opportunity types: ${invalid.join(", ")}`);
    const missing = rows.filter((row) => !row.ip_type).length;
    if (missing) errors.push(`Combined dataset contains ${missing} records with missing opportunity type.`);
  }
  const seen = new Set<string>(); let duplicateRows = 0;
  for (const row of rows) { const key = JSON.stringify(row); if (seen.has(key)) duplicateRows++; seen.add(key); }
  if (duplicateRows) warnings.push(`${duplicateRows} exact duplicate rows found.`);

  const students: Canonical["students"] = []; const courses: Canonical["courses"] = []; const companies: Canonical["companies"] = []; const opportunities: Canonical["opportunities"] = [];
  const studentIds = new Map<string, number>(); const courseIds = new Map<string, number>(); const companyIds = new Map<string, number>();
  for (const row of rows) {
    const roll = row.roll_no; const email = row.email; const contact = row.contact_no; const name = row.name; const courseName = row.course; const batch = row.batch;
    const identity = roll ? `roll:${roll.toLowerCase()}` : email ? `email:${email.toLowerCase()}` : contact ? `contact:${contact.toLowerCase()}` : name ? `name:${name.toLowerCase()}|${courseName?.toLowerCase() ?? ""}|${batch?.toLowerCase() ?? ""}` : null;
    let studentId: number | null = null;
    if (identity) {
      if (!studentIds.has(identity)) {
        studentId = students.length + 1; studentIds.set(identity, studentId);
        students.push({ id: studentId, roll_no: roll, name, email, contact_no: contact, gender: row.gender, category: row.category, course_name: courseName, batch });
      } else studentId = studentIds.get(identity)!;
    }
    let courseId: number | null = null;
    if (courseName) { const key = courseName.toLowerCase(); if (!courseIds.has(key)) { courseIds.set(key, courses.length + 1); courses.push({ id: courses.length + 1, name: courseName, active: 1 }); } courseId = courseIds.get(key)!; }
    const companyName = row.company_name;
    let companyId: number | null = null;
    if (companyName) { const matchKey = companyName.toLowerCase().replace(/[^a-z0-9]/g, ""); if (!companyIds.has(matchKey)) { companyIds.set(matchKey, companies.length + 1); companies.push({ id: companies.length + 1, name: companyName, match_key: matchKey }); } companyId = companyIds.get(matchKey)!; }
    const fin = parseFinancial(row.stipend_package);
    const selection = row.date_of_selection; const drive = row.date_of_circulation_of_drive;
    const evidence = companyName && (selection || row.verification_link) ? "EXPLICIT" : companyName || selection || row.verification_link || drive ? "PARTIAL" : row.stipend_package ? "FINANCIAL_ONLY" : "PROFILE_ONLY";
    const shouldCreate = evidence !== "PROFILE_ONLY" && ((datasetType === "placement" || datasetType === "internship") || Boolean(row.ip_type || companyName || row.stipend_package || selection));
    if (shouldCreate) {
      const typeText = datasetType === "placement" ? "placement" : datasetType === "internship" ? "internship" : row.ip_type?.toLowerCase() ?? "";
      const opportunityType = typeText.includes("intern") ? "Internship" : typeText.includes("placement") ? "Placement" : null;
      if (!opportunityType) { if (!errors.includes("Opportunity type could not be determined for one or more rows.")) errors.push("Opportunity type could not be determined for one or more rows."); continue; }
      opportunities.push({ id: opportunities.length + 1, student_id: studentId, company_id: companyId, course_id: courseId, opportunity_type: opportunityType, profile: row.profile, financial_min: fin.min, financial_max: fin.max, financial_currency: "INR", financial_period: fin.period, selection_date: parseDate(selection, yearLabel), drive_date: parseDate(drive, yearLabel), evidence_level: evidence, verification_link: row.verification_link });
    }
  }
  return { rows, canonical: { students, courses, companies, opportunities }, errors: [...new Set(errors)], warnings: [...new Set(warnings)], rawRows, rawColumns, headerRow, duplicateRows };
}

function getReport(rows: Row[], prepared: Prepared, filename: string) {
  return { source_filename: filename, raw_rows: prepared.rawRows, raw_columns: prepared.rawColumns, header_row: prepared.headerRow, table_rows: prepared.rows.length, table_columns: Object.keys(prepared.rows[0] ?? {}).length, cleaned_rows: prepared.rows.length, duplicate_rows: prepared.duplicateRows, canonical_counts: { students: prepared.canonical.students.length, companies: prepared.canonical.companies.length, courses: prepared.canonical.courses.length, opportunities: prepared.canonical.opportunities.length }, errors: prepared.errors, warnings: prepared.warnings };
}

async function datasetRows(academicYearId?: number) {
  let sql = `SELECT d.id,d.academic_year_id,ay.year_label,d.dataset_type,d.version,d.source_filename,d.row_count,d.status,d.uploaded_at,d.published_at,d.uploaded_by,(SELECT COUNT(*) FROM opportunities o WHERE o.dataset_id=d.id) AS imported_opportunities,(SELECT COUNT(*) FROM dataset_source_files f WHERE f.dataset_id=d.id) AS source_available FROM datasets d JOIN academic_years ay ON ay.id=d.academic_year_id`;
  const args: (string | number | null)[] = [];
  if (academicYearId) { sql += " WHERE d.academic_year_id=?"; args.push(academicYearId); }
  sql += " ORDER BY ay.start_year DESC,d.version DESC,d.id DESC";
  return rowObject((await statsDb.execute({ sql, args })).rows).map((r) => ({ id: number(r.id), academic_year_id: number(r.academic_year_id), academic_year: String(r.year_label ?? ""), dataset_type: String(r.dataset_type ?? ""), version: number(r.version), source_filename: String(r.source_filename ?? ""), row_count: number(r.row_count), status: String(r.status ?? ""), uploaded_at: String(r.uploaded_at ?? ""), published_at: valueText(r.published_at), uploaded_by: valueText(r.uploaded_by), imported_opportunities: number(r.imported_opportunities), imported: number(r.imported_opportunities) > 0 || number(r.source_available) === 0, source_available: number(r.source_available) > 0 }));
}

export async function GET(request: Request) {
  if (!await authorized(request)) return json({ error: "Unauthorized" }, 401);
  try {
    await ensureTables();
    const url = new URL(request.url); const action = url.searchParams.get("action");
    if (action === "years") {
      const rows = rowObject((await statsDb.execute("SELECT id,year_label,start_year,end_year,status,created_at FROM academic_years ORDER BY start_year DESC")).rows);
      return json({ count: rows.length, academic_years: rows.map((r) => ({ id: number(r.id), year_label: String(r.year_label), start_year: number(r.start_year), end_year: number(r.end_year), status: String(r.status), created_at: String(r.created_at ?? "") })) });
    }
    if (action === "datasets") {
      const year = Number(url.searchParams.get("academic_year_id"));
      const datasets = await datasetRows(Number.isInteger(year) && year > 0 ? year : undefined);
      return json({ count: datasets.length, datasets });
    }
    if (action === "dataset") {
      const id = Number(url.searchParams.get("dataset_id"));
      if (!Number.isInteger(id) || id < 1) return json({ detail: "A valid dataset_id is required." }, 400);
      const dataset = (await datasetRows()).find((item) => item.id === id);
      if (!dataset) return json({ detail: "Dataset not found" }, 404);
      const report = rowObject((await statsDb.execute({ sql: "SELECT id,rows_count,columns_count,duplicate_rows,error_count,warning_count,validation_status,report_json,created_at FROM dataset_validation_reports WHERE dataset_id=? ORDER BY id DESC LIMIT 1", args: [id] })).rows)[0];
      let validation = null;
      if (report) { let details: unknown = null; try { details = report.report_json ? JSON.parse(String(report.report_json)) : null; } catch { /* ignore malformed legacy report */ } validation = { id: report.id, rows: report.rows_count, columns: report.columns_count, duplicate_rows: report.duplicate_rows, errors: report.error_count, warnings: report.warning_count, status: report.validation_status, report: details, created_at: report.created_at }; }
      return json({ dataset, validation });
    }
    return json({ detail: "Unknown action" }, 400);
  } catch (error) { return json({ detail: error instanceof Error ? error.message : "Statistics request failed" }, 500); }
}

async function saveUpload(file: File, academicYearId: number, datasetType: string, uploadedBy: string) {
  const filename = file.name.split(/[\\/]/).pop() ?? "dataset";
  const extension = filename.toLowerCase().split(".").pop();
  if (!extension || !["csv", "xlsx", "xls"].includes(extension)) return json({ detail: "Only CSV, XLSX, and XLS files are supported." }, 400);
  if (file.size <= 0) return json({ detail: "Uploaded file is empty." }, 400);
  if (file.size > MAX_BYTES) return json({ detail: "Maximum upload size is 4 MiB." }, 413);
  if (!TYPES.has(datasetType)) return json({ detail: "Invalid dataset type." }, 400);
  const bytes = new Uint8Array(await file.arrayBuffer());
  const parsed = parseWorkbook(bytes);
  const year = rowObject((await statsDb.execute({ sql: "SELECT year_label FROM academic_years WHERE id=?", args: [academicYearId] })).rows)[0];
  if (!year) return json({ detail: "Academic year not found." }, 404);
  const prepared = prepareDataset(parsed.rows, datasetType, String(year.year_label), parsed.rawRows, parsed.rawColumns, parsed.headerRow);
  const report = getReport(prepared.rows, prepared, filename);
  const status = prepared.errors.length ? "failed" : "validated";
  const tx = await statsDb.transaction("write");
  let datasetId = 0; let version = 1;
  try {
    const versionRow = rowObject((await tx.execute({ sql: "SELECT COALESCE(MAX(version),0)+1 AS version FROM datasets WHERE academic_year_id=? AND dataset_type=?", args: [academicYearId, datasetType] })).rows)[0];
    version = number(versionRow.version);
    const inserted = await tx.execute({ sql: "INSERT INTO datasets (academic_year_id,dataset_type,version,source_filename,row_count,status,uploaded_by) VALUES (?,?,?,?,?,?,?)", args: [academicYearId, datasetType, version, filename, prepared.rows.length, status, uploadedBy || "admin"] });
    datasetId = Number(inserted.lastInsertRowid);
    await tx.execute({ sql: "INSERT INTO dataset_source_files (dataset_id,file_bytes,file_size,sha256,content_type) VALUES (?,?,?,?,?)", args: [datasetId, Buffer.from(bytes), bytes.length, createHash("sha256").update(bytes).digest("hex"), file.type || null] });
    await tx.execute({ sql: "INSERT INTO dataset_validation_reports (dataset_id,rows_count,columns_count,duplicate_rows,error_count,warning_count,validation_status,report_json) VALUES (?,?,?,?,?,?,?,?)", args: [datasetId, prepared.rows.length, report.table_columns, prepared.duplicateRows, prepared.errors.length, prepared.warnings.length, status === "failed" ? "failed" : "passed", JSON.stringify(report)] });
    await tx.commit();
  } catch (error) { await tx.rollback(); throw error; } finally { await tx.close(); }
  return json({ success: status === "validated", message: status === "validated" ? "Dataset validated successfully" : "Validation completed with errors", dataset: { id: datasetId, academic_year_id: academicYearId, academic_year: String(year.year_label), dataset_type: datasetType, version, filename, status }, validation: { raw_rows: prepared.rawRows, cleaned_rows: prepared.rows.length, ...report.canonical_counts, errors: prepared.errors.length, warnings: prepared.warnings.length, error_details: prepared.errors, warning_details: prepared.warnings } });
}

async function importDataset(datasetId: number) {
  const row = rowObject((await statsDb.execute({ sql: "SELECT d.academic_year_id,ay.year_label,d.dataset_type,d.status,d.published_at,d.source_filename,f.file_bytes FROM datasets d JOIN academic_years ay ON ay.id=d.academic_year_id LEFT JOIN dataset_source_files f ON f.dataset_id=d.id WHERE d.id=?", args: [datasetId] })).rows)[0];
  if (!row) return json({ detail: "Dataset not found" }, 404);
  if (row.status !== "validated" || row.published_at) return json({ detail: "Only validated, unpublished datasets can be imported." }, 400);
  const existingCount = number(rowObject((await statsDb.execute({ sql: "SELECT COUNT(*) AS count FROM opportunities WHERE dataset_id=?", args: [datasetId] })).rows)[0]?.count);
  if (existingCount) return json({ success: true, message: "Dataset is already imported", dataset: { id: datasetId, status: "validated", imported: true }, import: { students: 0, companies: 0, courses: 0, opportunities: existingCount } });
  if (!row.file_bytes) return json({ detail: "Validated source file is unavailable." }, 400);
  const bytes = row.file_bytes instanceof Uint8Array ? row.file_bytes : new Uint8Array(row.file_bytes as ArrayBuffer);
  const parsed = parseWorkbook(bytes);
  const prepared = prepareDataset(parsed.rows, String(row.dataset_type), String(row.year_label), parsed.rawRows, parsed.rawColumns, parsed.headerRow);
  if (prepared.errors.length) return json({ detail: { message: "Dataset validation now fails", errors: prepared.errors } }, 400);
  const tx = await statsDb.transaction("write");
  const maps = { students: new Map<number, number>(), courses: new Map<number, number>(), companies: new Map<number, number>() };
  try {
    const datasetCheck = rowObject((await tx.execute({ sql: "SELECT academic_year_id,status,published_at FROM datasets WHERE id=?", args: [datasetId] })).rows)[0];
    if (!datasetCheck || number(datasetCheck.academic_year_id) !== number(row.academic_year_id) || datasetCheck.status !== "validated" || datasetCheck.published_at) throw new Error("Dataset state changed; refresh and try again.");
    for (const course of prepared.canonical.courses) {
      const name = String(course.name);
      const found = rowObject((await tx.execute({ sql: "SELECT id FROM courses WHERE LOWER(name)=LOWER(?) LIMIT 1", args: [name] })).rows)[0];
      if (!found) { const result = await tx.execute({ sql: "INSERT INTO courses (name,course_group,active) VALUES (?,NULL,1)", args: [name] }); maps.courses.set(number(course.id), Number(result.lastInsertRowid)); }
      else maps.courses.set(number(course.id), number(found.id));
    }
    for (const company of prepared.canonical.companies) {
      const name = String(company.name); const key = String(company.match_key);
      const found = rowObject((await tx.execute({ sql: "SELECT id FROM companies WHERE match_key=? LIMIT 1", args: [key] })).rows)[0];
      if (!found) { const result = await tx.execute({ sql: "INSERT INTO companies (name,match_key) VALUES (?,?)", args: [name, key] }); maps.companies.set(number(company.id), Number(result.lastInsertRowid)); }
      else maps.companies.set(number(company.id), number(found.id));
    }
    for (const [index, student] of prepared.canonical.students.entries()) {
      const roll = valueText(student.roll_no);
      const found = roll ? rowObject((await tx.execute({ sql: "SELECT id FROM students WHERE roll_no=? LIMIT 1", args: [roll] })).rows)[0] : undefined;
      const courseName = valueText(student.course_name);
      const courseId = courseName ? number(maps.courses.get(number(prepared.canonical.courses.find((item) => item.name === courseName)?.id))) || null : null;
      let studentId: number;
      if (found) {
        studentId = number(found.id);
        await tx.execute({ sql: "UPDATE students SET name=?,email=?,contact_no=?,gender=?,category=?,course_id=?,batch=? WHERE id=?", args: [dbText(student.name), dbText(student.email), dbText(student.contact_no), dbText(student.gender), dbText(student.category), courseId, dbText(student.batch), studentId] });
      } else {
        // The existing schema requires a unique roll_no; preserve roll-less students with an internal dataset-scoped key.
        const storedRoll = roll ?? `legacy-${datasetId}-${index + 1}`;
        const result = await tx.execute({ sql: "INSERT INTO students (roll_no,name,email,contact_no,gender,category,course_id,batch) VALUES (?,?,?,?,?,?,?,?)", args: [storedRoll, dbText(student.name), dbText(student.email), dbText(student.contact_no), dbText(student.gender), dbText(student.category), courseId, dbText(student.batch)] });
        studentId = Number(result.lastInsertRowid);
      }
      maps.students.set(number(student.id), studentId);
    }
    for (const opportunity of prepared.canonical.opportunities) {
      await tx.execute({ sql: "INSERT INTO opportunities (student_id,company_id,academic_year_id,course_id,dataset_id,opportunity_type,profile,financial_min,financial_max,financial_currency,financial_period,selection_date,drive_date) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)", args: [opportunity.student_id === null ? null : maps.students.get(number(opportunity.student_id)) ?? null, opportunity.company_id === null ? null : maps.companies.get(number(opportunity.company_id)) ?? null, number(row.academic_year_id), opportunity.course_id === null ? null : maps.courses.get(number(opportunity.course_id)) ?? null, datasetId, dbText(opportunity.opportunity_type), dbText(opportunity.profile), dbNumber(opportunity.financial_min), dbNumber(opportunity.financial_max), dbText(opportunity.financial_currency) ?? "INR", dbText(opportunity.financial_period), dbText(opportunity.selection_date), dbText(opportunity.drive_date)] });
    }
    await tx.execute({ sql: "DELETE FROM dataset_source_files WHERE dataset_id=?", args: [datasetId] });
    await tx.commit();
  } catch (error) { await tx.rollback(); throw error; } finally { await tx.close(); }
  return json({ success: true, message: "Dataset imported successfully", dataset: { id: datasetId, academic_year_id: number(row.academic_year_id), academic_year: String(row.year_label), dataset_type: String(row.dataset_type), status: "validated", imported: true }, import: { students: prepared.canonical.students.length, companies: prepared.canonical.companies.length, courses: prepared.canonical.courses.length, opportunities: prepared.canonical.opportunities.length } });
}

export async function POST(request: Request) {
  if (!await authorized(request)) return json({ error: "Unauthorized" }, 401);
  try {
    await ensureTables();
    if (request.headers.get("content-type")?.includes("multipart/form-data")) {
      const form = await request.formData(); const action = String(form.get("action") ?? ""); const file = form.get("file");
      if (!(file instanceof File)) return json({ detail: "Choose a CSV or Excel file." }, 400);
      if (action === "preview") {
        if (file.size > MAX_BYTES) return json({ detail: "Files must be 4 MiB or smaller." }, 413);
        const parsed = parseWorkbook(new Uint8Array(await file.arrayBuffer()));
        return json({ filename: file.name, rows: parsed.rows.slice(0, 15) });
      }
      if (action !== "upload") return json({ detail: "Unknown action" }, 400);
      const yearId = Number(form.get("academic_year_id"));
      if (!Number.isInteger(yearId) || yearId < 1) return json({ detail: "Choose an academic year." }, 400);
      return await saveUpload(file, yearId, String(form.get("dataset_type") ?? ""), String(form.get("uploaded_by") ?? "admin").trim());
    }
    const body = await request.json() as Record<string, unknown>; const action = String(body.action ?? "");
    if (action === "create-year") {
      const label = String(body.year_label ?? "").trim(); const start = Number(body.start_year); const end = Number(body.end_year);
      if (!label || !Number.isInteger(start) || end !== start + 1) return json({ detail: "Enter a year label and consecutive start/end years." }, 400);
      const result = await statsDb.execute({ sql: "INSERT INTO academic_years (year_label,start_year,end_year,status) VALUES (?,?,?,'draft')", args: [label, start, end] });
      return json({ success: true, academic_year: { id: Number(result.lastInsertRowid), year_label: label, start_year: start, end_year: end, status: "draft" } });
    }
    const id = Number(body.dataset_id);
    if (["import", "publish", "delete"].includes(action) && (!Number.isInteger(id) || id < 1)) return json({ detail: "A valid dataset_id is required." }, 400);
    if (action === "import") return await importDataset(id);
    if (action === "publish") {
      const dataset = rowObject((await statsDb.execute({ sql: "SELECT d.academic_year_id,d.dataset_type,d.status,d.published_at,(SELECT COUNT(*) FROM opportunities o WHERE o.dataset_id=d.id) AS imported_opportunities,(SELECT COUNT(*) FROM dataset_source_files f WHERE f.dataset_id=d.id) AS source_available FROM datasets d WHERE d.id=?", args: [id] })).rows)[0];
      if (!dataset) return json({ detail: "Dataset not found" }, 404);
      if (dataset.status !== "validated" || dataset.published_at) return json({ detail: "Only validated, unpublished datasets can be published." }, 400);
      const opportunities = number(dataset.imported_opportunities);
      if (number(dataset.source_available) > 0) return json({ detail: "Import the dataset before publishing." }, 400);
      const report = rowObject((await statsDb.execute({ sql: "SELECT error_count,validation_status FROM dataset_validation_reports WHERE dataset_id=? ORDER BY id DESC LIMIT 1", args: [id] })).rows)[0];
      if (!report || number(report.error_count) > 0 || report.validation_status !== "passed") return json({ detail: "Dataset must have a passing validation report." }, 400);
      const tx = await statsDb.transaction("write");
      try { await tx.execute({ sql: "UPDATE datasets SET status='published',published_at=CURRENT_TIMESTAMP WHERE id=?", args: [id] }); await tx.execute({ sql: "INSERT INTO dataset_publish_history (dataset_id,published_by) VALUES (?,?)", args: [id, String(body.published_by ?? "admin")] }); await tx.commit(); }
      catch (error) { await tx.rollback(); throw error; } finally { await tx.close(); }
      return json({ success: true, message: "Dataset published successfully", dataset: { id, academic_year_id: number(dataset.academic_year_id), dataset_type: String(dataset.dataset_type), status: "published", imported_opportunities: opportunities } });
    }
    if (action === "delete") {
      const dataset = rowObject((await statsDb.execute({ sql: "SELECT status,published_at FROM datasets WHERE id=?", args: [id] })).rows)[0];
      if (!dataset) return json({ detail: "Dataset not found" }, 404);
      if (dataset.status !== "failed" || dataset.published_at) return json({ detail: "Only failed, unpublished datasets can be deleted." }, 400);
      await statsDb.execute({ sql: "DELETE FROM datasets WHERE id=?", args: [id] });
      return json({ success: true, message: "Failed dataset deleted." });
    }
    return json({ detail: "Unknown action" }, 400);
  } catch (error) {
    const message = error instanceof Error ? error.message : "Statistics administration request failed";
    const conflict = /unique|constraint/i.test(message);
    return json({ detail: conflict ? "Academic year or dataset already exists." : message }, conflict ? 409 : 500);
  }
}
