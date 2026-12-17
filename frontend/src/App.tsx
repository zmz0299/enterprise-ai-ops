/** 前端应用根路由配置（类似 Android Jetpack Navigation NavHost）。 */

import { Navigate, Route, Routes } from "react-router-dom";

import { ProtectedRoute } from "./components/ProtectedRoute";
import { IncidentsPage } from "./pages/IncidentsPage";
import { LoginPage } from "./pages/LoginPage";

export default function App() {
  return (
    <Routes>
      <Route path="/login" element={<LoginPage />} />
      <Route
        path="/incidents"
        element={
          <ProtectedRoute>
            <IncidentsPage />
          </ProtectedRoute>
        }
      />
      {/* 默认根路径与未匹配路径统一重定向至故障中心（未登录会自动再转到登录页） */}
      <Route path="*" element={<Navigate to="/incidents" replace />} />
    </Routes>
  );
}