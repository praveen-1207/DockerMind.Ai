export interface HealthStatus {
  python_version: string;
  python_compatible: boolean;
  ai_provider?: string;
  ai_model?: string;
  ai_error?: string;
  docker_running: boolean;
  static_check_available: boolean;
  private_import_available: boolean;
  git_available: boolean;
  cpu_arch: string;
  total_memory_mb: number;
  free_memory_mb: number;
}

export interface VerifyRepoResponse {
  valid: boolean;
  repo_name: string;
  owner: string;
  stars: number;
  size_kb: number;
  default_branch: string;
  accessible: boolean;
  message: string;
  session_id: string;
}

export interface UploadResponse {
  session_id: string;
  project_name: string;
  file_count: number;
  total_size_bytes: number;
  message: string;
}

export interface DependencyItem {
  name: string;
  version: string | null;
  dev: boolean;
}

export interface FileTreeNode {
  name: string;
  path: string;
  is_dir: boolean;
  size?: number;
  children?: FileTreeNode[];
}

export interface ProjectAnalysisResponse {
  session_id: string;
  project_name: string;
  language: string;
  framework: string;
  package_manager: string;
  dependency_files: string[];
  dependencies: DependencyItem[];
  entry_point: string;
  startup_command: string;
  port: number;
  env_variables: string[];
  private_snapshot: boolean;
  generation_issue?: string;
  has_dockerfile: boolean;
  has_compose: boolean;
  structure_tree: FileTreeNode[];
  recommended_base_image: string;
}

export interface DockerConfigResponse {
  session_id: string;
  dockerfile: string;
  dockerignore: string;
  docker_compose: string | null;
  base_image: string;
  port: number;
  strategy_notes: string[];
}

export interface SecurityAuditIssue {
  severity: 'critical' | 'high' | 'medium' | 'low' | 'info';
  rule_id: string;
  title: string;
  description: string;
  file: string;
  line: number | null;
  recommendation: string;
}

export interface SecurityAuditResponse {
  passed: boolean;
  score: number;
  critical_count: number;
  high_count: number;
  medium_count: number;
  low_count: number;
  issues: SecurityAuditIssue[];
}

export interface BuildStatusResponse {
  build_id: string;
  session_id: string;
  status: 'pending' | 'building' | 'success' | 'failed' | 'cancelled';
  current_stage: string;
  duration_seconds: number;
  image_name: string;
  log_lines: string[];
  exit_code: number | null;
  error_message: string | null;
}

export interface AutoFixResponse {
  build_id: string;
  session_id: string;
  attempt_number: number;
  max_attempts: number;
  error_summary: string;
  root_cause: string;
  suggested_fix: string;
  affected_file: string;
  original_snippet: string;
  replacement_snippet: string;
  diff: string;
  applied: boolean;
  remaining_attempts: number;
}

export interface FinalReportResponse {
  session_id: string;
  project_name: string;
  language: string;
  framework: string;
  build_status: string;
  build_duration_seconds: number;
  image_name: string;
  errors_identified: string[];
  errors_fixed: string[];
  security_findings_count: number;
  generated_files: string[];
  docker_build_command: string;
  docker_run_command: string;
  markdown_summary: string;
}
