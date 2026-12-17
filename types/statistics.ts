export interface YearOverview {
  totalOpportunities: number;
  uniqueStudents: number;
  uniqueCompanies: number;
  uniqueCourses: number;
  internships: number;
  placements: number;
  financialRecords: number;
}

export interface FinancialSummary {
  min: number | null;
  avg: number | null;
  max: number | null;
  count: number;
}

export interface LabelCount {
  label: string;
  opportunities: number;
}

export interface CourseStat {
  name: string;
  opportunities: number;
  internships: number;
  placements: number;
  students: number;
  companies: number;
}

export interface CompanyStat {
  name: string;
  opportunities: number;
}

export interface YearFinancials {
  internship: FinancialSummary;
  placement: FinancialSummary;
}

export interface YearStatistics {
  label: string;
  startYear: number;
  endYear: number;
  overview: YearOverview;
  financial: YearFinancials;
  gender: LabelCount[];
  categories: LabelCount[];
  courses: CourseStat[];
  companies: CompanyStat[];
}

export interface StatisticsResponse {
  generatedAt: string;
  years: YearStatistics[];
}
