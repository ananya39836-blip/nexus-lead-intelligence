export interface UserInfo {
  id: number;
  username: string;
  full_name: string;
  role: string;
  email: string;
}

export interface Lead {
  id: number;
  lead_uid: string;
  full_name: string;
  email: string;
  phone: string;
  company_name: string;
  job_title: string;
  industry: string;
  company_website: string;
  geography: string;
  source_name: string;
  campaign_id: string;
  acquisition_channel: string;
  business_requirement: string;
  estimated_budget: number;
  budget_tier: string;
  purchase_timeline: string;
  consent_status: boolean;
  do_not_contact: boolean;
  intake_status: string;
  lead_type?: string;
  qualification_category: string;
  qualification_score: number;
  priority_index: number;
  conversion_probability: number | null;
  outcome_status: string;
  assigned_rep_id: number | null;
  assigned_rep_name: string | null;
  is_duplicate_suspect: boolean;
  duplicate_of_id: number | null;
  is_synthetic: boolean;
  correlation_id: string;
  data_quality_score: number;
  created_at: string;
  updated_at: string;
}

export interface Representative {
  id: number;
  name: string;
  email: string;
  industries: string[];
  territories: string[];
  is_available: boolean;
  max_capacity: number;
  current_workload: number;
  avg_response_hours: number;
}

export interface DashboardData {
  kpis: {
    total_leads: number;
    new_leads: number;
    qualified_leads: number;
    high_priority_leads: number;
    awaiting_assignment: number;
    pending_followups: number;
    completed_automations: number;
    failed_automations: number;
  };
  qualification_distribution: { name: string; value: number }[];
  source_performance: { source: string; count: number; avg_score: number }[];
  representative_workload: {
    name: string;
    workload: number;
    capacity: number;
    avg_response_hours: number;
    is_available: boolean;
  }[];
  conversion_funnel: { stage: string; count: number }[];
  outcome_distribution: { name: string; value: number }[];
  synthetic_disclaimer: string;
}
