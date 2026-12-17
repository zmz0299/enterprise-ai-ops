# ============================================================
# 第一阶段（构建阶段）：使用 Node 20 将 TypeScript + React 打包为静态 dist/
# ============================================================
FROM node:20-alpine AS builder

WORKDIR /app

# 先单独复制依赖锁文件并安装，利用 Docker 分层缓存加速后续重建
COPY package.json package-lock.json ./
RUN npm ci

# 再复制前端源代码
COPY . .

# 打包期注入后端 API 地址（浏览器从 Windows 宿主机访问映射后的 8001 端口）
ARG VITE_API_BASE_URL=http://127.0.0.1:8001
ENV VITE_API_BASE_URL=${VITE_API_BASE_URL}

# 执行 TypeScript 编译检查与 Vite 生产打包
RUN npm run build

# ============================================================
# 第二阶段（运行阶段）：使用轻量 Nginx 仅托管编译好的 dist/ 静态文件
# ============================================================
FROM nginx:alpine

# 复制自定义 Nginx 配置（防止刷新 /incidents 出现 404）
COPY nginx.conf /etc/nginx/conf.d/default.conf

# 仅从第一阶段拷贝最终构建产物，丢弃体积庞大的 node_modules
COPY --from=builder /app/dist /usr/share/nginx/html

EXPOSE 80

CMD ["nginx", "-g", "daemon off;"]