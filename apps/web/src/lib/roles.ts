export type SessionUser = {
  subject: string;
  role: string;
  display_name: string;
};

export function homeForRole(role: string): string {
  if (role === "student") return "/student";
  if (role === "commission_member" || role === "commission_chair") return "/commission";
  if (role === "faculty_admin" || role === "system_admin") return "/admin";
  return "/login";
}
