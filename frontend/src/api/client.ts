/** 封装 Axios 网络客户端，自动携带 JWT 门禁卡并解析后端中文错误提示。 */

import axios from "axios";

// 本地存储 Token 的键名（类似 Android SharedPreferences 的 Key）
export const TOKEN_STORAGE_KEY = "enterprise_ai_ops_access_token";

// 读取 Vite 环境变量中的后端地址，未配置时回退到本地 8001 端口
const API_BASE_URL =
    import.meta.env.VITE_API_BASE_URL || "http://127.0.0.1:8001";

/** 全局共享 Axios 实例（类似 Android 单例 Retrofit/OkHttpClient） */
export const apiClient = axios.create({
    baseURL: `${API_BASE_URL}/api/v1`,
    timeout: 15000,
    headers: {
        "Content-Type": "application/json",
    },
});

// 请求拦截器：每次发请求前自动附上 Authorization: Bearer <token>
apiClient.interceptors.request.use((config) => {
    const token = localStorage.getItem(TOKEN_STORAGE_KEY);
    if (token) {
        config.headers.Authorization = `Bearer ${token}`;
    }
    return config;
});

/** 统一从 Axios 异常中提取 FastAPI 返回的 detail 中文提示 */
export function getErrorMessage(error: unknown, fallback = "请求失败，请稍后重试"): string {
    if (axios.isAxiosError(error)) {
        const detail = error.response?.data?.detail;
        if (typeof detail === "string" && detail.trim()) {
            return detail;
        }
        if (Array.isArray(detail) && detail.length > 0 && detail[0]?.msg) {
            return `参数校验失败：${detail[0].msg}`;
        }
        if (!error.response) {
            return "无法连接到后端服务，请确认 FastAPI 已启动";
        }
    }
    return fallback;
}