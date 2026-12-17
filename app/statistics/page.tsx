"use client";

import { useEffect, useState } from "react";
import type { StatisticsResponse } from "@/types/statistics";
import StatisticsCharts from "./StatisticsCharts";

export default function StatisticsPage() {
  const [data, setData] = useState<StatisticsResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let active = true;

    async function fetchStatistics() {
      try {
        const res = await fetch("/api/statistics");
        const payload = await res.json();

        if (!res.ok) {
          throw new Error(payload?.error ?? "Failed to load statistics");
        }

        if (active) setData(payload as StatisticsResponse);
      } catch (err) {
        if (active) {
          setError(err instanceof Error ? err.message : "Failed to load statistics");
        }
      } finally {
        if (active) setLoading(false);
      }
    }

    fetchStatistics();

    return () => {
      active = false;
    };
  }, []);

  const years = data?.years ?? [];
  const hasData = years.length > 0;

  return (
    <main className="w-full py-25 sm:py-10 md:py-14">
      {/* Hero */}
      <section className="w-full px-4 sm:px-5 md:px-10 pt-6 sm:pt-10 md:pt-14 lg:pt-20">
        <div className="mx-auto w-full max-w-6xl">
          <div className="rounded-2xl sm:rounded-3xl border border-[rgba(55,50,47,0.12)] bg-white/80 backdrop-blur-xl shadow-[0_20px_60px_rgba(0,0,0,0.08)] overflow-hidden">
            <div className="p-4 sm:p-6 md:p-8 lg:p-10">
              <div className="inline-flex w-fit items-center gap-2 rounded-full border border-[rgba(55,50,47,0.14)] bg-[#F7F1E8] px-3 sm:px-4 py-1 sm:py-1.5 text-[10px] sm:text-xs font-semibold tracking-wide text-[#37322F]">
                Placement Statistics
              </div>

              <h1 className="mt-3 sm:mt-4 font-(--font-yrsa) text-[32px] sm:text-[40px] md:text-[52px] lg:text-[64px] tracking-wide leading-[1.1] sm:leading-[1.05] text-[#37322F]">
                Internship &amp; Placement Insights
              </h1>

              <p className="mt-3 sm:mt-4 text-sm sm:text-base md:text-lg leading-relaxed text-[#605A57] max-w-2xl">
                A year-on-year view of recruitment activity, opportunities, and
                reported compensation for Shyam Lal College — every academic
                year shown together so trends are easy to compare.
              </p>

              {hasData ? (
                <div className="mt-5 sm:mt-6 flex flex-wrap gap-2">
                  {years.map((year) => (
                    <span
                      key={year.label}
                      className="inline-flex items-center rounded-full border border-[rgba(55,50,47,0.12)] bg-white px-2.5 sm:px-3 py-1 text-[11px] sm:text-xs font-medium text-[#37322F]"
                    >
                      {year.label}
                    </span>
                  ))}
                </div>
              ) : null}
            </div>
          </div>
        </div>
      </section>

      {/* Body */}
      <div className="pt-10 sm:pt-14">
        {loading ? (
          <div className="flex items-center justify-center min-h-[300px]">
            <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-[#37322F]" />
          </div>
        ) : error ? (
          <div className="mx-auto w-full max-w-6xl px-4 sm:px-5 md:px-10">
            <div className="rounded-2xl border border-[rgba(220,38,38,0.25)] bg-red-50/80 p-6 text-sm text-red-700">
              {error}
            </div>
          </div>
        ) : !hasData ? (
          <div className="mx-auto w-full max-w-6xl px-4 sm:px-5 md:px-10">
            <div className="rounded-2xl border border-[rgba(55,50,47,0.12)] bg-white/80 p-6 text-sm text-[#605A57]">
              No published placement statistics are available yet. Once an
              academic year dataset is published, its insights will appear here.
            </div>
          </div>
        ) : (
          <StatisticsCharts data={data as StatisticsResponse} />
        )}
      </div>
    </main>
  );
}
