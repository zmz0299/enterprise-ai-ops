/** 用户注册、登录与当前用户信息接口封装。 */

import { apiClient } from "./client";
import type {
    LoginPayload,
    RegisterPayload,
    TokenResponse,
    User,
} from "../types/api";

/** 注册普通员工账号 */
export async function registerUser(payload: RegisterPayload): Promise<User> {
    const { data } = await apiClient.post<User>("/auth/register", payload);
    return data;
}

/** 邮箱密码登录并换取 JWT 门禁卡 */
export async function loginUser(payload: LoginPayload): Promise<TokenResponse> {
    const { data } = await apiClient.post<TokenResponse>("/auth/login", payload);
    return data;
}

/** 凭当前 JWT 获取登录用户信息 */
export async function fetchCurrentUser(): Promise<User> {
    const { data } = await apiClient.get<User>("/auth/me");
    return data;
}