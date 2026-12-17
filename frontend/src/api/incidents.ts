/** IT 故障提交、列表筛选、详情查看与更新接口封装。 */

import { apiClient } from "./client";
import type {
    CreateIncidentPayload,
    Incident,
    IncidentListResponse,
    IncidentSeverity,
    IncidentStatus,
    UpdateIncidentPayload,
} from "../types/api";

export interface IncidentListParams {
    status?: IncidentStatus;
    severity?: IncidentSeverity;
    skip?: number;
    limit?: number;
}

/** 查询故障分页列表 */
export async function fetchIncidents(
    params: IncidentListParams = {},
): Promise<IncidentListResponse> {
    const { data } = await apiClient.get<IncidentListResponse>("/incidents", {
        params,
    });
    return data;
}

/** 查询单条故障详情 */
export async function fetchIncidentDetail(incidentId: string): Promise<Incident> {
    const { data } = await apiClient.get<Incident>(`/incidents/${incidentId}`);
    return data;
}

/** 提交新故障 */
export async function createIncident(
    payload: CreateIncidentPayload,
): Promise<Incident> {
    const { data } = await apiClient.post<Incident>("/incidents", payload);
    return data;
}

/** 运维工程师或管理员局部更新故障 */
export async function updateIncident(
    incidentId: string,
    payload: UpdateIncidentPayload,
): Promise<Incident> {
    const { data } = await apiClient.patch<Incident>(
        `/incidents/${incidentId}`,
        payload,
    );
    return data;
}