/** 登录路由守卫组件：未持有本地 JWT 门禁卡时自动重定向至登录页。 */

import type { ReactNode } from "react";
import { Navigate } from "react-router-dom";

import { TOKEN_STORAGE_KEY } from "../api/client";

interface ProtectedRouteProps {
    children: ReactNode;
}

/** 包裹受保护的页面组件（类似 Android 路由登录拦截器） */
export function ProtectedRoute({ children }: ProtectedRouteProps) {
    const token = localStorage.getItem(TOKEN_STORAGE_KEY);
    if (!token) {
        return <Navigate to="/login" replace />;
    }
    return <>{children}</>;
}