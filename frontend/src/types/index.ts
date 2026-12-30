export interface User {
  id: string;
  email: string;
  full_name: string;
  role: 'user' | 'admin';
  profile_type: 'student' | 'fresher' | 'experienced';
  is_active: boolean;
  notification_preferences?: NotificationPreferences;
  created_at?: string;
}

export interface NotificationPreferences {
  email_alerts: boolean;
  daily_alerts: boolean;
  weekly_recommendations: boolean;
  interview_reminders: boolean;
  deadline_reminders: boolean;
  job_closure_alerts: boolean;
  min_match_score: number;
}

export interface CandidateProfile {
  user_id: string;
  full_name: string;
  phone: string;
  location: string;
  headline: string;
  summary: string;
  profile_type: 'student' | 'fresher' | 'experienced';
  target_roles: string[];
  preferred_locations: string[];
  preferred_work_modes: string[];
  expected_salary: string;
  years_of_experience: number;
  skills: string[];
  soft_skills: string[];
  education: Array<Record<string, any>>;
  experience: Array<Record<string, any>>;
  projects: Array<Record<string, any>>;
  certifications: string[];
  achievements: string[];
  linkedin_url: string;
  github_url: string;
  portfolio_url: string;
  completion_percentage: number;
}

export interface JobMatch {
  match_score: number;
  skill_score: number;
  experience_score: number;
  education_score: number;
  title_score: number;
  location_score: number;
  matching_skills: string[];
  missing_skills: string[];
  explanation: string;
  alternative_roles: string[];
}

export interface Job {
  id: string;
  external_id: string;
  source: string;
  title: string;
  company: string;
  company_logo?: string;
  location: string;
  country?: string;
  work_mode: string;
  employment_type: string;
  experience_level: string;
  description: string;
  required_skills: string[];
  salary_min?: number;
  salary_max?: number;
  salary_currency?: string;
  salary_text?: string;
  apply_url: string;
  supports_direct_apply: boolean;
  posted_at?: string;
  last_checked_at?: string;
  availability_status?: string;
  is_saved?: boolean;
  match?: JobMatch | null;
}

export interface JobSource {
  provider: string;
  name: string;
  description: string;
  requires_credentials: boolean;
  is_configured: boolean;
  supports_direct_apply: boolean;
  enabled: boolean;
  boards: string[];
  status: string;
  last_synced_at?: string;
  last_sync_count?: number;
  total_jobs_fetched?: number;
  last_error?: string;
}

export interface Resume {
  id: string;
  title: string;
  original_filename: string;
  file_type: string;
  version: number;
  raw_text: string;
  parsed: Record<string, any>;
  target_role: string;
  ats_score: number;
  quality_score: number;
  created_at: string;
}

export interface ResumeAnalysis {
  id?: string;
  resume_id?: string;
  ats_score: number;
  quality_score: number;
  section_score: number;
  contact_score: number;
  keyword_score: number;
  impact_score: number;
  job_match_score?: number | null;
  technical_skills: string[];
  soft_skills: string[];
  matching_skills: string[];
  missing_skills: string[];
  action_verbs_found: string[];
  quantified_metrics_count: number;
  grammar_suggestions: Array<{ issue: string; suggestion: string }>;
  formatting_recommendations: string[];
  section_analysis: Array<{ section: string; present: boolean; status: string; note: string }>;
  improvement_suggestions: string[];
  score_breakdown: Array<{ metric: string; score: number }>;
  disclaimer: string;
}

export interface Application {
  id: string;
  job_id: string;
  job_title: string;
  company: string;
  location: string;
  source: string;
  apply_url: string;
  application_method: 'direct' | 'external';
  supports_direct_apply: boolean;
  submission_reference?: string | null;
  status: string;
  status_source: string;
  notes: string;
  interview_date?: string | null;
  follow_up_date?: string | null;
  created_at: string;
  updated_at: string;
}
