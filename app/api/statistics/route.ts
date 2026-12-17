import { NextResponse } from "next/server";
import { statsDb } from "@/lib/db-statistics";
import type {
  StatisticsResponse,
  YearStatistics,
  FinancialSummary,
} from "@/types/statistics";

export const dynamic = "force-dynamic";

function toNumber(value: unknown): number {
  if (value === null || value === undefined) return 0;
  const parsed = Number(value);
  return Number.isFinite(parsed) ? parsed : 0;
}

function toNullableNumber(value: unknown): number | null {
  if (value === null || value === undefined || value === "") return null;
  const parsed = Number(value);
  return Number.isFinite(parsed) ? parsed : null;
}

function emptyFinancial(): FinancialSummary {
  return { min: null, avg: null, max: null, count: 0 };
}

/**
 * Returns the documented placement/internship statistics for every academic
 * year that has a published dataset, in a single payload. Years are expected
 * to be combined into cross-year charts on the client.
 */
export async function GET() {
  try {
    // ----------------------------------------------------------
    // Academic years + the latest published version of each dataset type
    // ----------------------------------------------------------

    const yearRows = (
      await statsDb.execute({
        sql: `
          SELECT
            ay.id AS year_id,
            ay.year_label,
            ay.start_year,
            ay.end_year,
            d.id AS dataset_id
          FROM academic_years ay
          JOIN datasets d
            ON d.academic_year_id = ay.id
           AND d.status = 'published'
           AND d.id = (
             SELECT latest.id
             FROM datasets latest
             WHERE latest.academic_year_id = ay.id
               AND latest.dataset_type = d.dataset_type
               AND latest.status = 'published'
             ORDER BY latest.version DESC, latest.id DESC
             LIMIT 1
           )
          WHERE ay.status IN ('draft', 'published')
          ORDER BY ay.start_year ASC, d.dataset_type ASC
        `,
        args: [],
      })
    ).rows;

    const yearByDataset = new Map<number, YearStatistics>();
    const yearById = new Map<number, YearStatistics>();
    const years: YearStatistics[] = [];

    for (const row of yearRows) {
      const datasetId = toNullableNumber(row.dataset_id);
      if (datasetId === null) continue;

      const yearId = toNumber(row.year_id);
      let year = yearById.get(yearId);
      if (!year) {
        year = {
          label: String(row.year_label ?? ""),
          startYear: toNumber(row.start_year),
          endYear: toNumber(row.end_year),
          overview: {
            totalOpportunities: 0,
            uniqueStudents: 0,
            uniqueCompanies: 0,
            uniqueCourses: 0,
            internships: 0,
            placements: 0,
            financialRecords: 0,
          },
          financial: {
            internship: emptyFinancial(),
            placement: emptyFinancial(),
          },
          gender: [],
          categories: [],
          courses: [],
          companies: [],
        };
        yearById.set(yearId, year);
        years.push(year);
      }

      yearByDataset.set(datasetId, year);
    }

    if (years.length === 0) {
      return NextResponse.json({
        generatedAt: new Date().toISOString(),
        years: [],
      } satisfies StatisticsResponse);
    }

    const datasetIds = [...yearByDataset.keys()];
    const placeholders = datasetIds.map(() => "?").join(", ");

    // ----------------------------------------------------------
    // Overview + opportunity type split
    // ----------------------------------------------------------

    const overviewRows = (
      await statsDb.execute({
        sql: `
          SELECT
            o.academic_year_id,
            COUNT(*) AS total_opportunities,
            COUNT(DISTINCT o.student_id) AS unique_students,
            COUNT(DISTINCT o.company_id) AS unique_companies,
            COUNT(DISTINCT o.course_id) AS unique_courses,
            SUM(CASE WHEN o.opportunity_type = 'Internship' THEN 1 ELSE 0 END) AS internships,
            SUM(CASE WHEN o.opportunity_type = 'Placement' THEN 1 ELSE 0 END) AS placements,
            SUM(CASE WHEN o.financial_max IS NOT NULL THEN 1 ELSE 0 END) AS financial_records
          FROM opportunities o
          WHERE o.dataset_id IN (${placeholders})
          GROUP BY o.academic_year_id
        `,
        args: datasetIds,
      })
    ).rows;

    for (const row of overviewRows) {
      const year = yearById.get(toNumber(row.academic_year_id));
      if (!year) continue;

      year.overview = {
        totalOpportunities: toNumber(row.total_opportunities),
        uniqueStudents: toNumber(row.unique_students),
        uniqueCompanies: toNumber(row.unique_companies),
        uniqueCourses: toNumber(row.unique_courses),
        internships: toNumber(row.internships),
        placements: toNumber(row.placements),
        financialRecords: toNumber(row.financial_records),
      };
    }

    // ----------------------------------------------------------
    // Financials (reported values, as-is)
    // ----------------------------------------------------------

    const financialRows = (
      await statsDb.execute({
        sql: `
          SELECT
            o.academic_year_id,
            o.opportunity_type,
            MIN(o.financial_max) AS min_value,
            MAX(o.financial_max) AS max_value,
            AVG(o.financial_max) AS avg_value,
            COUNT(*) AS count_value
          FROM opportunities o
          WHERE o.dataset_id IN (${placeholders})
            AND o.financial_max IS NOT NULL
          GROUP BY o.academic_year_id, o.opportunity_type
        `,
        args: datasetIds,
      })
    ).rows;

    for (const row of financialRows) {
      const year = yearById.get(toNumber(row.academic_year_id));
      if (!year) continue;

      const summary: FinancialSummary = {
        min: toNullableNumber(row.min_value),
        avg: toNullableNumber(row.avg_value),
        max: toNullableNumber(row.max_value),
        count: toNumber(row.count_value),
      };

      if (String(row.opportunity_type) === "Placement") {
        year.financial.placement = summary;
      } else {
        year.financial.internship = summary;
      }
    }

    // ----------------------------------------------------------
    // Gender
    // ----------------------------------------------------------

    const genderRows = (
      await statsDb.execute({
        sql: `
          SELECT
            o.academic_year_id,
            COALESCE(NULLIF(TRIM(s.gender), ''), 'Not reported') AS label,
            COUNT(*) AS opportunities
          FROM opportunities o
          LEFT JOIN students s ON s.id = o.student_id
          WHERE o.dataset_id IN (${placeholders})
          GROUP BY o.academic_year_id, label
          ORDER BY opportunities DESC
        `,
        args: datasetIds,
      })
    ).rows;

    for (const row of genderRows) {
      const year = yearById.get(toNumber(row.academic_year_id));
      if (!year) continue;

      year.gender.push({
        label: String(row.label),
        opportunities: toNumber(row.opportunities),
      });
    }

    // ----------------------------------------------------------
    // Categories
    // ----------------------------------------------------------

    const categoryRows = (
      await statsDb.execute({
        sql: `
          SELECT
            o.academic_year_id,
            COALESCE(NULLIF(TRIM(s.category), ''), 'Not reported') AS label,
            COUNT(*) AS opportunities
          FROM opportunities o
          LEFT JOIN students s ON s.id = o.student_id
          WHERE o.dataset_id IN (${placeholders})
          GROUP BY o.academic_year_id, label
          ORDER BY opportunities DESC
        `,
        args: datasetIds,
      })
    ).rows;

    for (const row of categoryRows) {
      const year = yearById.get(toNumber(row.academic_year_id));
      if (!year) continue;

      year.categories.push({
        label: String(row.label),
        opportunities: toNumber(row.opportunities),
      });
    }

    // ----------------------------------------------------------
    // Courses
    // ----------------------------------------------------------

    const courseRows = (
      await statsDb.execute({
        sql: `
          SELECT
            o.academic_year_id,
            COALESCE(c.name, 'Course not reported') AS name,
            COUNT(*) AS opportunities,
            SUM(CASE WHEN o.opportunity_type = 'Placement' THEN 1 ELSE 0 END) AS placements,
            SUM(CASE WHEN o.opportunity_type = 'Internship' THEN 1 ELSE 0 END) AS internships,
            COUNT(DISTINCT o.student_id) AS students,
            COUNT(DISTINCT o.company_id) AS companies
          FROM opportunities o
          LEFT JOIN courses c ON c.id = o.course_id
          WHERE o.dataset_id IN (${placeholders})
          GROUP BY o.academic_year_id, c.id, c.name
          ORDER BY opportunities DESC
        `,
        args: datasetIds,
      })
    ).rows;

    for (const row of courseRows) {
      const year = yearById.get(toNumber(row.academic_year_id));
      if (!year) continue;

      year.courses.push({
        name: String(row.name),
        opportunities: toNumber(row.opportunities),
        internships: toNumber(row.internships),
        placements: toNumber(row.placements),
        students: toNumber(row.students),
        companies: toNumber(row.companies),
      });
    }

    // ----------------------------------------------------------
    // Companies
    // ----------------------------------------------------------

    const companyRows = (
      await statsDb.execute({
        sql: `
          SELECT
            o.academic_year_id,
            COALESCE(c.name, 'Company not reported') AS name,
            COUNT(*) AS opportunities
          FROM opportunities o
          LEFT JOIN companies c ON c.id = o.company_id
          WHERE o.dataset_id IN (${placeholders})
          GROUP BY o.academic_year_id, c.id, c.name
          ORDER BY opportunities DESC
        `,
        args: datasetIds,
      })
    ).rows;

    for (const row of companyRows) {
      const year = yearById.get(toNumber(row.academic_year_id));
      if (!year) continue;

      year.companies.push({
        name: String(row.name),
        opportunities: toNumber(row.opportunities),
      });
    }

    return NextResponse.json({
      generatedAt: new Date().toISOString(),
      years,
    } satisfies StatisticsResponse);
  } catch {
    return NextResponse.json(
      { error: "Failed to fetch statistics", years: [], generatedAt: new Date().toISOString() },
      { status: 500 },
    );
  }
}
