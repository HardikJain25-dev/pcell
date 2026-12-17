"use client";

import * as React from "react";
import { BarChart } from "@mui/x-charts/BarChart";
import { LineChart } from "@mui/x-charts/LineChart";
import { PieChart } from "@mui/x-charts/PieChart";
import { useDrawingArea } from "@mui/x-charts/hooks";
import type { StatisticsResponse, YearStatistics } from "@/types/statistics";

/* =========================================================
   DASHBOARD DESIGN SYSTEM
========================================================= */

const COLORS = {
  background: "#F5F6FA",
  surface: "#FFFFFF",
  primary: "#4F46E5",
  internship: "#0891B2",
  placement: "#7C3AED",
  success: "#059669",
  financial: "#D97706",
  text: "#111111",
  muted: "#64748B",
  border: "#E1E5EE",
  grid: "#E9ECF3",
  danger: "#DC2626",
};

const CHART_COLORS = [
  "#4F46E5",
  "#0891B2",
  "#059669",
  "#7C3AED",
  "#D97706",
  "#DB2777",
  "#2563EB",
  "#0D9488",
  "#9333EA",
  "#EA580C",
  "#64748B",
  "#65A30D",
];

const GENDER_COLORS: Record<string, string> = {
  Male: "#0891B2",
  Female: "#7C3AED",
  Other: "#059669",
};

const PLACEHOLDERS = new Set([
  "",
  "-",
  "--",
  "unknown",
  "not reported",
  "not available",
  "not mentioned",
  "not specified",
  "not provided",
  "n/a",
  "na",
  "n.a.",
  "none",
  "null",
  "course not reported",
  "company not reported",
]);

function isReported(value: string): boolean {
  return !PLACEHOLDERS.has(value.trim().toLowerCase());
}

function formatNumber(value: number): string {
  return value.toLocaleString("en-IN");
}

function compact(value: number): string {
  const abs = Math.abs(value);

  if (abs >= 1_000_000) {
    return `${(value / 1_000_000).toLocaleString("en-IN", {
      maximumFractionDigits: 1,
    })}M`;
  }

  if (abs >= 1_000) {
    return `${(value / 1_000).toLocaleString("en-IN", {
      maximumFractionDigits: 1,
    })}k`;
  }

  return String(value);
}

function formatCurrency(value: number | null): string {
  if (value === null || !Number.isFinite(value)) return "—";

  return `₹${Math.round(value).toLocaleString("en-IN")}`;
}

function financialValue(value: number | null): number {
  return value !== null && Number.isFinite(value) ? value : 0;
}

/* =========================================================
   CHART STYLING
========================================================= */

function chartStyles() {
  return {
    width: "100%",

    "& .MuiChartsAxis-line, & .MuiChartsAxis-tick": {
      stroke: COLORS.border,
    },

    "& .MuiChartsAxis-tickLabel": {
      fill: COLORS.muted,
      fontSize: "11px",
      fontFamily: "Montserrat, sans-serif",
    },

    "& .MuiChartsAxis-label": {
      fill: COLORS.muted,
      fontSize: "11px",
      fontWeight: 600,
      fontFamily: "Montserrat, sans-serif",
    },

    "& .MuiChartsGrid-line": {
      stroke: COLORS.grid,
      strokeDasharray: "4 5",
    },

    "& .MuiBarElement-root": {
      transition: "opacity 180ms ease",
    },

    "& .MuiBarLabel-root": {
      fill: COLORS.text,
      fontSize: "10px",
      fontWeight: 600,
      fontFamily: "Montserrat, sans-serif",
    },

    "& .MuiChartsLegend-label": {
      fill: COLORS.muted,
      fontSize: "11px",
      fontFamily: "Montserrat, sans-serif",
    },

    "& .MuiChartsLegend-mark": {
      rx: 3,
    },

    "& .MuiChartsTooltip-paper": {
      backgroundColor: COLORS.surface,
      border: `1px solid ${COLORS.border}`,
      borderRadius: "12px",
      boxShadow: "0 12px 36px rgba(17, 17, 17, 0.10)",
    },

    "& .MuiChartsTooltip-cell": {
      color: COLORS.muted,
      fontSize: "12px",
      fontFamily: "Montserrat, sans-serif",
    },

    "& .MuiChartsTooltip-labelCell, & .MuiChartsTooltip-valueCell, & .MuiChartsTooltip-axisValueCell":
      {
        color: COLORS.text,
        fontWeight: 600,
        fontSize: "12px",
      },
  };
}

const VERTICAL_MARGIN = {
  top: 24,
  right: 24,
  bottom: 42,
  left: 64,
};

const HORIZONTAL_MARGIN = {
  top: 18,
  right: 28,
  bottom: 36,
  left: 145,
};

function legendProps() {
  return {
    direction: "horizontal" as const,
    position: {
      vertical: "bottom" as const,
      horizontal: "center" as const,
    },
  };
}

function barSlotProps() {
  return {
    legend: legendProps(),
    tooltip: {
      trigger: "axis" as const,
    },
  };
}

/* =========================================================
   REUSABLE UI
========================================================= */

function SectionHeader({
  eyebrow,
  title,
  description,
}: {
  eyebrow: string;
  title: string;
  description: string;
}) {
  return (
    <div className="max-w-3xl">
      <div className="inline-flex items-center gap-2 rounded-full border border-[#E1E5EE] bg-white px-3.5 py-1.5">
        <span className="h-1.5 w-1.5 rounded-full bg-[#4F46E5]" />

        <span className="font-montserrat text-[10px] font-semibold uppercase tracking-[0.13em] text-[#64748B]">
          {eyebrow}
        </span>
      </div>

      <h2
        className="mt-4 text-2xl font-normal leading-tight tracking-tight text-[#111111] sm:text-3xl md:text-4xl"
        style={{ fontFamily: "'Libre Caslon Display', serif" }}
      >
        {title}
      </h2>

      <p className="mt-2 max-w-2xl text-sm leading-6 text-[#64748B] sm:text-base">
        {description}
      </p>
    </div>
  );
}

function ChartCard({
  title,
  subtitle,
  badge,
  accent = COLORS.primary,
  children,
}: {
  title: string;
  subtitle?: string;
  badge?: string;
  accent?: string;
  children: React.ReactNode;
}) {
  return (
    <article
      className="min-w-0 overflow-hidden rounded-2xl border bg-white transition duration-300 hover:-translate-y-0.5"
      style={{
        borderColor: COLORS.border,
        boxShadow: "0 4px 18px rgba(17, 17, 17, 0.025)",
      }}
    >
      <div className="flex items-start justify-between gap-3 px-4 pt-5 sm:px-6 sm:pt-6">
        <div className="flex min-w-0 items-start gap-3">
          <span
            className="mt-1 h-9 w-1 shrink-0 rounded-full"
            style={{ backgroundColor: accent }}
          />

          <div className="min-w-0">
            <h3 className="text-sm font-semibold tracking-tight text-[#111111] sm:text-base">
              {title}
            </h3>

            {subtitle ? (
              <p className="mt-1 text-xs leading-5 text-[#64748B] sm:text-[13px]">
                {subtitle}
              </p>
            ) : null}
          </div>
        </div>

        {badge ? (
          <span className="shrink-0 rounded-full bg-[#F5F6FA] px-2.5 py-1 text-[10px] font-semibold text-[#64748B] sm:text-[11px]">
            {badge}
          </span>
        ) : null}
      </div>

      <div className="min-w-0 px-1 pb-3 pt-4 sm:px-3">{children}</div>
    </article>
  );
}

function StatCard({
  label,
  value,
  caption,
  accent,
  icon,
}: {
  label: string;
  value: string;
  caption: string;
  accent: string;
  icon: string;
}) {
  return (
    <article className="group relative overflow-hidden rounded-2xl border border-[#E1E5EE] bg-white p-4 transition duration-300 hover:-translate-y-1 hover:shadow-[0_12px_30px_rgba(17,17,17,0.06)] sm:p-5">
      <div className="flex items-start justify-between gap-3">
        <p className="text-[10px] font-semibold uppercase leading-5 tracking-[0.09em] text-[#64748B] sm:text-[11px]">
          {label}
        </p>

        <span
          className="flex h-9 w-9 shrink-0 items-center justify-center rounded-xl text-base"
          style={{
            color: accent,
            backgroundColor: `${accent}12`,
          }}
          aria-hidden="true"
        >
          {icon}
        </span>
      </div>

      <p
        className="mt-4 break-words text-2xl font-normal tracking-tight text-[#111111] sm:text-3xl lg:text-[34px]"
        style={{ fontFamily: "'Libre Caslon Display', serif" }}
      >
        {value}
      </p>

      <p className="mt-2 text-[11px] leading-5 text-[#64748B] sm:text-xs">
        {caption}
      </p>

      <span
        className="absolute bottom-0 left-0 h-[3px] w-full origin-left scale-x-0 transition-transform duration-300 group-hover:scale-x-100"
        style={{ backgroundColor: accent }}
      />
    </article>
  );
}

function EmptyChart({ message }: { message: string }) {
  return (
    <div className="flex min-h-[220px] items-center justify-center px-6 text-center">
      <div>
        <span className="mx-auto flex h-11 w-11 items-center justify-center rounded-full bg-[#F5F6FA] text-lg text-[#64748B]">
          —
        </span>

        <p className="mt-3 text-sm font-medium text-[#111111]">
          Not enough reported data
        </p>

        <p className="mt-1 text-xs leading-5 text-[#64748B]">{message}</p>
      </div>
    </div>
  );
}

function PieCenterLabel({
  title,
  caption,
}: {
  title: string;
  caption: string;
}) {
  const { width, height, left, top } = useDrawingArea();

  return (
    <>
      <text
        x={left + width / 2}
        y={top + height / 2 - 8}
        textAnchor="middle"
        dominantBaseline="central"
        style={{
          fill: COLORS.text,
          fontSize: 23,
          fontWeight: 700,
          fontFamily: "Montserrat, sans-serif",
        }}
      >
        {title}
      </text>

      <text
        x={left + width / 2}
        y={top + height / 2 + 14}
        textAnchor="middle"
        dominantBaseline="central"
        style={{
          fill: COLORS.muted,
          fontSize: 10,
          fontFamily: "Montserrat, sans-serif",
        }}
      >
        {caption}
      </text>
    </>
  );
}

/* =========================================================
   MAIN DASHBOARD
========================================================= */

export default function StatisticsCharts({
  data,
}: {
  data: StatisticsResponse;
}) {
  const years = data.years;

  const chartSx = React.useMemo(() => chartStyles(), []);

  const yearLabels = React.useMemo(
    () => years.map((year) => year.label),
    [years],
  );

  /* -------------------- TOTALS -------------------- */

  const totals = React.useMemo(() => {
    const companyNames = new Set<string>();
    const courseNames = new Set<string>();

    for (const year of years) {
      for (const company of year.companies) {
        if (isReported(company.name)) companyNames.add(company.name.trim());
      }

      for (const course of year.courses) {
        if (isReported(course.name)) courseNames.add(course.name.trim());
      }
    }

    return {
      opportunities: years.reduce(
        (sum, year) => sum + year.overview.totalOpportunities,
        0,
      ),
      internships: years.reduce(
        (sum, year) => sum + year.overview.internships,
        0,
      ),
      placements: years.reduce(
        (sum, year) => sum + year.overview.placements,
        0,
      ),
      companies: companyNames.size,
      courses: courseNames.size,
      academicYears: years.length,
      students: years.reduce(
        (sum, year) => sum + year.overview.uniqueStudents,
        0,
      ),
    };
  }, [years]);

  /* -------------------- OPPORTUNITY MIX -------------------- */

  const opportunityMix = React.useMemo(
    () =>
      [
        {
          id: "internship",
          label: "Internships",
          value: totals.internships,
          color: COLORS.internship,
        },
        {
          id: "placement",
          label: "Placements",
          value: totals.placements,
          color: COLORS.placement,
        },
      ].filter((item) => item.value > 0),
    [totals.internships, totals.placements],
  );

  const hasOpportunityMix = opportunityMix.length > 0;

  /* -------------------- COURSE RANKING -------------------- */

  const topCourses = React.useMemo(() => {
    const rank = new Map<string, number>();

    for (const year of years) {
      for (const course of year.courses) {
        if (!isReported(course.name)) continue;

        rank.set(
          course.name,
          (rank.get(course.name) ?? 0) + course.opportunities,
        );
      }
    }

    return [...rank.entries()]
      .sort((a, b) => b[1] - a[1])
      .slice(0, 8)
      .map(([name]) => name);
  }, [years]);

  /* -------------------- COMPANY RANKING -------------------- */

  const topCompanies = React.useMemo(() => {
    const rank = new Map<string, number>();

    for (const year of years) {
      for (const company of year.companies) {
        if (!isReported(company.name)) continue;

        rank.set(
          company.name,
          (rank.get(company.name) ?? 0) + company.opportunities,
        );
      }
    }

    return [...rank.entries()]
      .sort((a, b) => b[1] - a[1])
      .slice(0, 8)
      .map(([name]) => name);
  }, [years]);

  /* -------------------- GENDER -------------------- */

  const genderLabels = React.useMemo(() => {
    const rank = new Map<string, number>();

    for (const year of years) {
      for (const entry of year.gender) {
        if (!isReported(entry.label)) continue;

        rank.set(
          entry.label,
          (rank.get(entry.label) ?? 0) + entry.opportunities,
        );
      }
    }

    return [...rank.entries()]
      .sort((a, b) => b[1] - a[1])
      .map(([label]) => label);
  }, [years]);

  /* -------------------- CATEGORIES -------------------- */

  const categoryLabels = React.useMemo(() => {
    const rank = new Map<string, number>();

    for (const year of years) {
      for (const entry of year.categories) {
        if (!isReported(entry.label)) continue;

        rank.set(
          entry.label,
          (rank.get(entry.label) ?? 0) + entry.opportunities,
        );
      }
    }

    return [...rank.entries()]
      .sort((a, b) => b[1] - a[1])
      .slice(0, 6)
      .map(([label]) => label);
  }, [years]);

  /* -------------------- FINANCIAL DATA -------------------- */

  const hasInternshipFinancial = years.some(
    (year) => year.financial.internship.count > 0,
  );

  const hasPlacementFinancial = years.some(
    (year) => year.financial.placement.count > 0,
  );

  const hasFinancialData =
    hasInternshipFinancial || hasPlacementFinancial;

  /* -------------------- VALUE HELPERS -------------------- */

  function courseValue(year: YearStatistics, name: string): number {
    return year.courses.find((course) => course.name === name)?.opportunities ?? 0;
  }

  function companyValue(year: YearStatistics, name: string): number {
    return (
      year.companies.find((company) => company.name === name)?.opportunities ??
      0
    );
  }

  function genderValue(year: YearStatistics, label: string): number {
    return (
      year.gender.find((entry) => entry.label === label)?.opportunities ?? 0
    );
  }

  function categoryValue(year: YearStatistics, label: string): number {
    return (
      year.categories.find((entry) => entry.label === label)?.opportunities ??
      0
    );
  }

  /* -------------------- EMPTY STATE -------------------- */

  if (years.length === 0) {
    return (
      <div className="mx-auto w-full max-w-6xl px-4 py-12 sm:px-6 lg:px-8">
        <div className="rounded-2xl border border-[#E1E5EE] bg-white p-8 text-center">
          <h2
            className="text-2xl text-[#111111]"
            style={{ fontFamily: "'Libre Caslon Display', serif" }}
          >
            No statistics available yet
          </h2>

          <p className="mt-2 text-sm leading-6 text-[#64748B]">
            Published academic-year datasets will appear here when available.
          </p>
        </div>
      </div>
    );
  }

  /* =========================================================
     RENDER
  ========================================================= */

  return (
    <div
      className="mx-auto w-full max-w-[1440px] space-y-14 px-4 pb-16 sm:space-y-16 sm:px-6 md:px-8 lg:px-10"
      style={{ color: COLORS.text }}
    >
      {/* OVERVIEW */}

      <section className="space-y-6">
        <SectionHeader
          eyebrow="Dashboard overview"
          title="The numbers at a glance"
          description="A consolidated view of documented placement and internship activity across published academic years."
        />

        <div className="grid grid-cols-2 gap-3 sm:grid-cols-2 sm:gap-4 lg:grid-cols-3 xl:grid-cols-6">
          <StatCard
            label="Opportunities"
            value={formatNumber(totals.opportunities)}
            caption="Documented records"
            accent={COLORS.primary}
            icon="↗"
          />

          <StatCard
            label="Internships"
            value={formatNumber(totals.internships)}
            caption="Across all academic years"
            accent={COLORS.internship}
            icon="↗"
          />

          <StatCard
            label="Placements"
            value={formatNumber(totals.placements)}
            caption="Across all academic years"
            accent={COLORS.placement}
            icon="✓"
          />

          <StatCard
            label="Companies"
            value={formatNumber(totals.companies)}
            caption="Distinct reported recruiters"
            accent={COLORS.success}
            icon="⌂"
          />

          <StatCard
            label="Courses"
            value={formatNumber(totals.courses)}
            caption="Distinct reported programmes"
            accent={COLORS.financial}
            icon="▤"
          />

          <StatCard
            label="Academic years"
            value={formatNumber(totals.academicYears)}
            caption="Included in this report"
            accent={COLORS.primary}
            icon="◷"
          />
        </div>
      </section>

      {/* YEAR-ON-YEAR ANALYTICS */}

      <section className="space-y-6">
        <SectionHeader
          eyebrow="Historical performance"
          title="How each year compares"
          description="Compare internship and placement volumes across academic years using a consistent scale."
        />

        <div className="grid grid-cols-1 gap-4 lg:grid-cols-3 lg:gap-5">
          <div className="min-w-0 lg:col-span-2">
            <ChartCard
              title="Internships vs placements"
              subtitle="Documented opportunities per academic year"
              badge={`${formatNumber(totals.opportunities)} records`}
              accent={COLORS.primary}
            >
              <BarChart
                height={340}
                margin={VERTICAL_MARGIN}
                grid={{ horizontal: true }}
                xAxis={[
                  {
                    data: yearLabels,
                    scaleType: "band",
                  },
                ]}
                yAxis={[
                  {
                    valueFormatter: (value: number) => compact(value),
                  },
                ]}
                series={[
                  {
                    data: years.map((year) => year.overview.internships),
                    label: "Internships",
                    color: COLORS.internship,
                    barLabel: (item) =>
                      item.value ? compact(item.value) : null,
                  },
                  {
                    data: years.map((year) => year.overview.placements),
                    label: "Placements",
                    color: COLORS.placement,
                    barLabel: (item) =>
                      item.value ? compact(item.value) : null,
                  },
                ]}
                borderRadius={5}
                sx={chartSx}
                slotProps={barSlotProps()}
              />
            </ChartCard>
          </div>

          <ChartCard
            title="Opportunity mix"
            subtitle="Internships compared with placements"
            accent={COLORS.internship}
          >
            {hasOpportunityMix ? (
              <PieChart
                height={340}
                margin={{ top: 10, right: 10, bottom: 45, left: 10 }}
                sx={chartSx}
                series={[
                  {
                    innerRadius: 70,
                    outerRadius: 112,
                    paddingAngle: 3,
                    cornerRadius: 5,
                    data: opportunityMix,
                    highlightScope: {
                      fade: "global",
                      highlight: "item",
                    },
                    valueFormatter: (item) =>
                      `${formatNumber(item.value)} records`,
                  },
                ]}
                slotProps={{
                  legend: legendProps(),
                  tooltip: { trigger: "item" },
                }}
              >
                <PieCenterLabel
                  title={formatNumber(totals.opportunities)}
                  caption="opportunities"
                />
              </PieChart>
            ) : (
              <EmptyChart message="Opportunity-type records are not available." />
            )}
          </ChartCard>
        </div>

        <ChartCard
          title="Participation across academic years"
          subtitle="Unique students, companies and courses reported in each dataset"
          badge={`${totals.academicYears} academic years`}
          accent={COLORS.success}
        >
          <BarChart
            height={350}
            margin={VERTICAL_MARGIN}
            grid={{ horizontal: true }}
            xAxis={[
              {
                data: yearLabels,
                scaleType: "band",
              },
            ]}
            yAxis={[
              {
                valueFormatter: (value: number) => compact(value),
              },
            ]}
            series={[
              {
                data: years.map((year) => year.overview.uniqueStudents),
                label: "Students",
                color: COLORS.primary,
              },
              {
                data: years.map((year) => year.overview.uniqueCompanies),
                label: "Companies",
                color: COLORS.internship,
              },
              {
                data: years.map((year) => year.overview.uniqueCourses),
                label: "Courses",
                color: COLORS.success,
              },
            ]}
            borderRadius={4}
            sx={chartSx}
            slotProps={barSlotProps()}
          />
        </ChartCard>
      </section>

      {/* COURSE ANALYTICS */}

      {topCourses.length > 0 ? (
        <section className="space-y-6">
          <SectionHeader
            eyebrow="Academic distribution"
            title="Opportunities by course"
            description="Explore which programmes account for the most documented opportunities and compare their activity across academic years."
          />

          <ChartCard
            title="Top programmes"
            subtitle="Ranked by total documented opportunities"
            badge={`${topCourses.length} programmes`}
            accent={COLORS.financial}
          >
            <BarChart
              height={Math.max(350, topCourses.length * 58)}
              layout="horizontal"
              margin={HORIZONTAL_MARGIN}
              grid={{ vertical: true }}
              yAxis={[
                {
                  data: topCourses,
                  scaleType: "band",
                },
              ]}
              xAxis={[
                {
                  valueFormatter: (value: number) => compact(value),
                },
              ]}
              series={years.map((year, index) => ({
                data: topCourses.map((name) => courseValue(year, name)),
                label: year.label,
                color: CHART_COLORS[index % CHART_COLORS.length],
              }))}
              borderRadius={4}
              sx={chartSx}
              slotProps={barSlotProps()}
            />
          </ChartCard>
        </section>
      ) : null}

      {/* RECRUITER ANALYTICS */}

      {topCompanies.length > 0 ? (
        <section className="space-y-6">
          <SectionHeader
            eyebrow="Recruiter ecosystem"
            title="Company participation"
            description="See which reported recruiters contributed the most opportunities across the available academic years."
          />

          <ChartCard
            title="Most active recruiters"
            subtitle="Ranked by documented opportunities"
            badge={`${topCompanies.length} recruiters`}
            accent={COLORS.placement}
          >
            <BarChart
              height={Math.max(350, topCompanies.length * 58)}
              layout="horizontal"
              margin={HORIZONTAL_MARGIN}
              grid={{ vertical: true }}
              yAxis={[
                {
                  data: topCompanies,
                  scaleType: "band",
                },
              ]}
              xAxis={[
                {
                  valueFormatter: (value: number) => compact(value),
                },
              ]}
              series={years.map((year, index) => ({
                data: topCompanies.map((name) => companyValue(year, name)),
                label: year.label,
                color: CHART_COLORS[index % CHART_COLORS.length],
              }))}
              borderRadius={4}
              sx={chartSx}
              slotProps={barSlotProps()}
            />
          </ChartCard>
        </section>
      ) : null}

      {/* DIVERSITY ANALYTICS */}

      {(genderLabels.length > 0 || categoryLabels.length > 0) && (
        <section className="space-y-6">
          <SectionHeader
            eyebrow="Representation"
            title="Who is being reached"
            description="Aggregate gender and category distributions based on documented opportunity records. These charts describe recorded data, not the entire student population."
          />

          <div className="grid grid-cols-1 gap-4 lg:grid-cols-2 lg:gap-5">
            {genderLabels.length > 0 ? (
              <ChartCard
                title="Gender distribution"
                subtitle="Reported gender by academic year"
                accent={COLORS.internship}
              >
                <BarChart
                  height={350}
                  margin={VERTICAL_MARGIN}
                  grid={{ horizontal: true }}
                  xAxis={[
                    {
                      data: yearLabels,
                      scaleType: "band",
                    },
                  ]}
                  yAxis={[
                    {
                      valueFormatter: (value: number) => compact(value),
                    },
                  ]}
                  series={genderLabels.map((label, index) => ({
                    data: years.map((year) => genderValue(year, label)),
                    label,
                    stack: "gender",
                    color:
                      GENDER_COLORS[label] ??
                      CHART_COLORS[index % CHART_COLORS.length],
                  }))}
                  borderRadius={3}
                  sx={chartSx}
                  slotProps={barSlotProps()}
                />
              </ChartCard>
            ) : null}

            {categoryLabels.length > 0 ? (
              <ChartCard
                title="Category distribution"
                subtitle="Reported category by academic year"
                accent={COLORS.placement}
              >
                <BarChart
                  height={350}
                  margin={VERTICAL_MARGIN}
                  grid={{ horizontal: true }}
                  xAxis={[
                    {
                      data: yearLabels,
                      scaleType: "band",
                    },
                  ]}
                  yAxis={[
                    {
                      valueFormatter: (value: number) => compact(value),
                    },
                  ]}
                  series={categoryLabels.map((label, index) => ({
                    data: years.map((year) => categoryValue(year, label)),
                    label,
                    stack: "category",
                    color: CHART_COLORS[index % CHART_COLORS.length],
                  }))}
                  borderRadius={3}
                  sx={chartSx}
                  slotProps={barSlotProps()}
                />
              </ChartCard>
            ) : null}
          </div>
        </section>
      )}

      {/* FINANCIAL ANALYTICS */}

      {hasFinancialData ? (
        <section className="space-y-6">
          <SectionHeader
            eyebrow="Compensation insights"
            title="Reported compensation"
            description="Explore minimum, average and maximum reported financial values across academic years. Values are shown as recorded and are not automatically converted into monthly stipends or annual packages."
          />

          <div className="grid grid-cols-1 gap-4 lg:grid-cols-2 lg:gap-5">
            {hasInternshipFinancial ? (
              <ChartCard
                title="Internship reported values"
                subtitle="Minimum, average and maximum by year"
                accent={COLORS.internship}
              >
                <BarChart
                  height={350}
                  margin={VERTICAL_MARGIN}
                  grid={{ horizontal: true }}
                  xAxis={[
                    {
                      data: yearLabels,
                      scaleType: "band",
                    },
                  ]}
                  yAxis={[
                    {
                      valueFormatter: (value: number) => formatCurrency(value),
                    },
                  ]}
                  series={[
                    {
                      data: years.map((year) =>
                        year.financial.internship.count > 0
                          ? financialValue(year.financial.internship.min)
                          : null,
                      ),
                      label: "Minimum",
                      color: "#0891B2",
                    },
                    {
                      data: years.map((year) =>
                        year.financial.internship.count > 0
                          ? financialValue(year.financial.internship.avg)
                          : null,
                      ),
                      label: "Average",
                      color: "#059669",
                    },
                    {
                      data: years.map((year) =>
                        year.financial.internship.count > 0
                          ? financialValue(year.financial.internship.max)
                          : null,
                      ),
                      label: "Maximum",
                      color: "#D97706",
                    },
                  ]}
                  borderRadius={4}
                  sx={chartSx}
                  slotProps={barSlotProps()}
                />
              </ChartCard>
            ) : null}

            {hasPlacementFinancial ? (
              <ChartCard
                title="Placement reported values"
                subtitle="Minimum, average and maximum by year"
                accent={COLORS.placement}
              >
                <BarChart
                  height={350}
                  margin={VERTICAL_MARGIN}
                  grid={{ horizontal: true }}
                  xAxis={[
                    {
                      data: yearLabels,
                      scaleType: "band",
                    },
                  ]}
                  yAxis={[
                    {
                      valueFormatter: (value: number) => formatCurrency(value),
                    },
                  ]}
                  series={[
                    {
                      data: years.map((year) =>
                        year.financial.placement.count > 0
                          ? financialValue(year.financial.placement.min)
                          : null,
                      ),
                      label: "Minimum",
                      color: "#0891B2",
                    },
                    {
                      data: years.map((year) =>
                        year.financial.placement.count > 0
                          ? financialValue(year.financial.placement.avg)
                          : null,
                      ),
                      label: "Average",
                      color: "#059669",
                    },
                    {
                      data: years.map((year) =>
                        year.financial.placement.count > 0
                          ? financialValue(year.financial.placement.max)
                          : null,
                      ),
                      label: "Maximum",
                      color: "#D97706",
                    },
                  ]}
                  borderRadius={4}
                  sx={chartSx}
                  slotProps={barSlotProps()}
                />
              </ChartCard>
            ) : null}
          </div>

                    {hasInternshipFinancial && hasPlacementFinancial ? (
            <div className="grid grid-cols-1 gap-4">
  <ChartCard
    title="Historical trends"
    subtitle="Compare recorded opportunities across academic years."
    accent={COLORS.primary}
  >
    <LineChart
      height={440}
      margin={{
        top: 24,
        right: 32,
        bottom: 48,
        left: 64,
      }}
      grid={{ horizontal: true }}
      xAxis={[
        {
          data: yearLabels,
          scaleType: "point",
          label: "Academic year",
        },
      ]}
      yAxis={[
        {
          valueFormatter: (value: number) => compact(value),
          label: "Number of records",
        },
      ]}
      series={[
        {
          data: years.map((year) => year.overview.internships),
          label: "Internship",
          color: COLORS.internship,
          showMark: true,
          curve: "monotoneX",
        },
        {
          data: years.map((year) => year.overview.placements),
          label: "Placement",
          color: COLORS.placement,
          showMark: true,
          curve: "monotoneX",
        },
      ]}
      sx={chartSx}
      slotProps={barSlotProps()}
    />
  </ChartCard>
</div>
          ) : null}
        </section>
      ) : null}

      {/* METHODOLOGY */}

      <section>
        <div className="overflow-hidden rounded-2xl border border-[#E1E5EE] bg-white">
          <div className="grid grid-cols-1 md:grid-cols-[1fr_1.5fr]">
            <div className="flex flex-col justify-center bg-[#F5F6FA] p-6 sm:p-8">
              <span className="text-[10px] font-semibold uppercase tracking-[0.14em] text-[#64748B]">
                Transparency
              </span>

              <h2
                className="mt-3 text-2xl font-normal leading-tight text-[#111111] sm:text-3xl"
                style={{ fontFamily: "'Libre Caslon Display', serif" }}
              >
                About this data
              </h2>

              <p className="mt-3 text-sm leading-6 text-[#64748B]">
                Understanding how to interpret the figures helps put the
                dashboard into context.
              </p>
            </div>

            <div className="p-6 sm:p-8">
              <ul className="space-y-4 text-sm leading-6 text-[#64748B]">
                <li className="flex items-start gap-3">
                  <span className="mt-2 h-1.5 w-1.5 shrink-0 rounded-full bg-[#4F46E5]" />

                  <span>
                    Figures come from the published academic-year datasets
                    returned by the statistics API.
                  </span>
                </li>

                <li className="flex items-start gap-3">
                  <span className="mt-2 h-1.5 w-1.5 shrink-0 rounded-full bg-[#0891B2]" />

                  <span>
                    Historical records with incomplete information are retained
                    in the overall opportunity counts. Unreported labels are
                    omitted from selected categorical charts.
                  </span>
                </li>

                <li className="flex items-start gap-3">
                  <span className="mt-2 h-1.5 w-1.5 shrink-0 rounded-full bg-[#059669]" />

                  <span>
                    Gender and category visualizations show aggregate
                    opportunity records. They should not be interpreted as
                    unique-student counts.
                  </span>
                </li>

                <li className="flex items-start gap-3">
                  <span className="mt-2 h-1.5 w-1.5 shrink-0 rounded-full bg-[#D97706]" />

                  <span>
                    Financial figures are displayed using the values returned
                    by the API. The source may not specify whether a value is
                    monthly, annual, or tied to another reporting period.
                  </span>
                </li>

                <li className="flex items-start gap-3">
                  <span className="mt-2 h-1.5 w-1.5 shrink-0 rounded-full bg-[#7C3AED]" />

                  <span>
                    Figures across different academic years are added together
                    for the overall KPIs. A student or company appearing in
                    multiple years may therefore be counted more than once
                    across those years.
                  </span>
                </li>
              </ul>

              <div className="mt-6 border-t border-[#E1E5EE] pt-4">
                <p className="text-[11px] text-[#64748B]">
                  Report generated{" "}
                  {data.generatedAt
                    ? new Date(data.generatedAt).toLocaleString("en-IN", {
                        dateStyle: "medium",
                        timeStyle: "short",
                      })
                    : "at an unspecified time"}
                </p>
              </div>
            </div>
          </div>
        </div>
      </section>
    </div>
  );
}