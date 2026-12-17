/** 后端接口统一 TypeScript 类型定义（类似 Kotlin 的网络 DTO data class）。 */

export type UserRole = "employee" | "engineer" | "admin";

export type IncidentSeverity = "low" | "medium" | "high" | "critical";

export type IncidentStatus =
    | "open"
    | "investigating"
    | "waiting_approval"
    | "resolved"
    | "closed";

/** 用户信息响应体（对应后端 UserResponse） */
export interface User {
    id: string;
    email: string;
    full_name: string;
    role: UserRole;
    is_active: boolean;
    created_at: string;
}

/** 登录成功令牌响应体（对应后端 TokenResponse） */
export interface TokenResponse {
    access_token: string;
    token_type: string;
}

/** 注册请求体（对应后端 UserRegisterRequest） */
export interface RegisterPayload {
    email: string;
    password: string;
    full_name: string;
}

/** 登录请求体（对应后端 UserLoginRequest） */
export interface LoginPayload {
    email: string;
    password: string;
}

/** 单条故障详情响应体（对应后端 IncidentResponse） */
export interface Incident {
    id: string;
    incident_no: string;
    title: string;
    description: string;
    service_name: string | null;
    severity: IncidentSeverity;
    status: IncidentStatus;
    created_by: string;
    assigned_to: string | null;
    graph_thread_id: string | null;
    diagnosis_summary: string | null;
    final_report: Record<string, unknown> | null;
    created_at: string;
    updated_at: string;
}

/** 故障分页列表响应体（对应后端 IncidentListResponse） */
export interface IncidentListResponse {
    total: number;
    items: Incident[];
}

/** 创建故障请求体（对应后端 IncidentCreateRequest） */
export interface CreateIncidentPayload {
    title: string;
    description: string;
    service_name?: string | null;
    severity?: IncidentSeverity;
}

/** 运维/管理员局部更新故障请求体（对应后端 IncidentUpdateRequest） */
export interface UpdateIncidentPayload {
    status?: IncidentStatus;
    severity?: IncidentSeverity;
    service_name?: string | null;
    diagnosis_summary?: string | null;
}