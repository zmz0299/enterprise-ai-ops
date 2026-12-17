/** 故障管理主页面：登录用户信息、提交故障、条件筛选分页列表与故障详情抽屉。 */

import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import axios from "axios";
import {
    Button,
    Card,
    Descriptions,
    Drawer,
    Form,
    Input,
    Layout,
    Modal,
    Select,
    Space,
    Spin,
    Table,
    Tag,
    Typography,
    message,
} from "antd";
import type { ColumnsType } from "antd/es/table";

import { fetchCurrentUser } from "../api/auth";
import { TOKEN_STORAGE_KEY, getErrorMessage } from "../api/client";
import {
    createIncident,
    fetchIncidentDetail,
    fetchIncidents,
    updateIncident,
} from "../api/incidents";
import type {
    CreateIncidentPayload,
    Incident,
    IncidentSeverity,
    IncidentStatus,
    UpdateIncidentPayload,
    UserRole,
} from "../types/api";

const { Header, Content } = Layout;
const { Title, Text } = Typography;

// 角色中文映射与标签颜色
const ROLE_LABELS: Record<UserRole, { text: string; color: string }> = {
    employee: { text: "普通员工", color: "blue" },
    engineer: { text: "运维工程师", color: "purple" },
    admin: { text: "系统管理员", color: "red" },
};

// 故障严重等级中文映射与颜色
const SEVERITY_MAP: Record<IncidentSeverity, { text: string; color: string }> = {
    low: { text: "低危", color: "default" },
    medium: { text: "中危", color: "blue" },
    high: { text: "高危", color: "orange" },
    critical: { text: "致命", color: "red" },
};

// 故障处理状态中文映射与颜色
const STATUS_MAP: Record<IncidentStatus, { text: string; color: string }> = {
    open: { text: "待处理", color: "gold" },
    investigating: { text: "排查中", color: "processing" },
    waiting_approval: { text: "待审批", color: "warning" },
    resolved: { text: "已解决", color: "success" },
    closed: { text: "已关闭", color: "default" },
};

/** 将后端 ISO 时间字符串格式化为易读的本地时间 */
function formatDateTime(isoString: string): string {
    return new Date(isoString).toLocaleString("zh-CN", { hour12: false });
}

export function IncidentsPage() {
    const navigate = useNavigate();
    const queryClient = useQueryClient();

    // 列表筛选与分页状态（类似 Compose 的 UI State）
    const [statusFilter, setStatusFilter] = useState<IncidentStatus | undefined>();
    const [severityFilter, setSeverityFilter] = useState<IncidentSeverity | undefined>();
    const [page, setPage] = useState(1);
    const pageSize = 10;

    // 提交故障弹窗与详情抽屉开关状态
    const [createOpen, setCreateOpen] = useState(false);
    const [selectedIncidentId, setSelectedIncidentId] = useState<string | null>(null);

    const [createForm] = Form.useForm<CreateIncidentPayload>();
    const [updateForm] = Form.useForm<UpdateIncidentPayload>();

    // 1. 加载当前登录用户信息（验证门禁卡真实有效）
    const {
        data: currentUser,
        error: meError,
        isLoading: meLoading,
    } = useQuery({
        queryKey: ["current-user"],
        queryFn: fetchCurrentUser,
        retry: false,
    });

    // 如果令牌过期或无效（401），自动清除本地 Token 并跳回登录页
    useEffect(() => {
        if (axios.isAxiosError(meError) && meError.response?.status === 401) {
            localStorage.removeItem(TOKEN_STORAGE_KEY);
            message.warning("登录状态已失效，请重新登录");
            navigate("/login", { replace: true });
        }
    }, [meError, navigate]);

    // 2. 分页查询故障列表（筛选条件或页码变化时自动重新请求）
    const {
        data: incidentList,
        isLoading: listLoading,
        refetch: refetchList,
    } = useQuery({
        queryKey: ["incidents", statusFilter, severityFilter, page, pageSize],
        queryFn: () =>
            fetchIncidents({
                status: statusFilter,
                severity: severityFilter,
                skip: (page - 1) * pageSize,
                limit: pageSize,
            }),
        enabled: Boolean(currentUser),
    });

    // 3. 查询选中的单条故障详情（仅在点击“查看详情”打开抽屉时触发）
    const { data: incidentDetail, isLoading: detailLoading } = useQuery({
        queryKey: ["incident-detail", selectedIncidentId],
        queryFn: () => fetchIncidentDetail(selectedIncidentId!),
        enabled: Boolean(selectedIncidentId),
    });

    // 当详情数据加载完成时，同步回填到运维更新表单
    useEffect(() => {
        if (incidentDetail) {
            updateForm.setFieldsValue({
                status: incidentDetail.status,
                severity: incidentDetail.severity,
                service_name: incidentDetail.service_name ?? "",
                diagnosis_summary: incidentDetail.diagnosis_summary ?? "",
            });
        }
    }, [incidentDetail, updateForm]);

    // 4. 提交新故障的异步变更（类似 ViewModel 提交后触发列表 refresh）
    const createMutation = useMutation({
        mutationFn: createIncident,
        onSuccess: (created) => {
            message.success(`故障已提交，单号：${created.incident_no}`);
            setCreateOpen(false);
            createForm.resetFields();
            setPage(1);
            // 通知故障列表缓存失效并自动重新拉取最新数据
            void queryClient.invalidateQueries({ queryKey: ["incidents"] });
        },
        onError: (error) => {
            message.error(getErrorMessage(error, "提交故障失败"));
        },
    });

    // 5. 运维工程师/管理员更新故障状态与诊断摘要
    const updateMutation = useMutation({
        mutationFn: ({
            id,
            payload,
        }: {
            id: string;
            payload: UpdateIncidentPayload;
        }) => updateIncident(id, payload),
        onSuccess: () => {
            message.success("故障状态已更新");
            void queryClient.invalidateQueries({ queryKey: ["incidents"] });
            void queryClient.invalidateQueries({
                queryKey: ["incident-detail", selectedIncidentId],
            });
        },
        onError: (error) => {
            message.error(getErrorMessage(error, "更新故障失败"));
        },
    });

    /** 退出登录：清空本地令牌与查询缓存并跳回登录页 */
    const handleLogout = () => {
        localStorage.removeItem(TOKEN_STORAGE_KEY);
        queryClient.clear();
        navigate("/login", { replace: true });
    };

    // 判断当前用户是否具备运维修改权限（前端展示控制，真正拦截仍在后端 RBAC）
    const canEditIncident =
        currentUser?.role === "engineer" || currentUser?.role === "admin";

    // Ant Design 表格列配置
    const columns: ColumnsType<Incident> = [
        {
            title: "故障单号",
            dataIndex: "incident_no",
            key: "incident_no",
            width: 190,
            render: (value: string) => <Text code>{value}</Text>,
        },
        {
            title: "故障标题",
            dataIndex: "title",
            key: "title",
        },
        {
            title: "涉及服务",
            dataIndex: "service_name",
            key: "service_name",
            width: 140,
            render: (value: string | null) => value || <Text type="secondary">未指定</Text>,
        },
        {
            title: "严重等级",
            dataIndex: "severity",
            key: "severity",
            width: 100,
            render: (value: IncidentSeverity) => (
                <Tag color={SEVERITY_MAP[value].color}>{SEVERITY_MAP[value].text}</Tag>
            ),
        },
        {
            title: "当前状态",
            dataIndex: "status",
            key: "status",
            width: 110,
            render: (value: IncidentStatus) => (
                <Tag color={STATUS_MAP[value].color}>{STATUS_MAP[value].text}</Tag>
            ),
        },
        {
            title: "提交时间",
            dataIndex: "created_at",
            key: "created_at",
            width: 180,
            render: (value: string) => formatDateTime(value),
        },
        {
            title: "操作",
            key: "action",
            width: 110,
            render: (_, record) => (
                <Button type="link" onClick={() => setSelectedIncidentId(record.id)}>
                    查看详情
                </Button>
            ),
        },
    ];

    return (
        <Layout style={{ minHeight: "100vh", background: "#f5f7fa" }}>
            <Header
                style={{
                    background: "#fff",
                    padding: "0 24px",
                    display: "flex",
                    alignItems: "center",
                    justifyContent: "space-between",
                    borderBottom: "1px solid #f0f0f0",
                }}
            >
                <Title level={4} style={{ margin: 0 }}>
                    企业级智能 IT 运维平台 · 故障中心
                </Title>

                <Space size="middle">
                    {meLoading ? (
                        <Spin size="small" />
                    ) : currentUser ? (
                        <>
                            <Text>
                                {currentUser.full_name}（{currentUser.email}）
                            </Text>
                            <Tag color={ROLE_LABELS[currentUser.role].color}>
                                {ROLE_LABELS[currentUser.role].text}
                            </Tag>
                        </>
                    ) : null}
                    <Button onClick={handleLogout}>退出登录</Button>
                </Space>
            </Header>

            <Content style={{ padding: 24, maxWidth: 1200, width: "100%", margin: "0 auto" }}>
                <Card
                    title="故障单列表"
                    extra={
                        <Space>
                            <Select<IncidentStatus>
                                allowClear
                                placeholder="按状态筛选"
                                style={{ width: 130 }}
                                value={statusFilter}
                                onChange={(val) => {
                                    setStatusFilter(val);
                                    setPage(1);
                                }}
                                options={Object.entries(STATUS_MAP).map(([value, info]) => ({
                                    value: value as IncidentStatus,
                                    label: info.text,
                                }))}
                            />
                            <Select<IncidentSeverity>
                                allowClear
                                placeholder="按等级筛选"
                                style={{ width: 130 }}
                                value={severityFilter}
                                onChange={(val) => {
                                    setSeverityFilter(val);
                                    setPage(1);
                                }}
                                options={Object.entries(SEVERITY_MAP).map(([value, info]) => ({
                                    value: value as IncidentSeverity,
                                    label: info.text,
                                }))}
                            />
                            <Button onClick={() => void refetchList()}>刷新</Button>
                            <Button type="primary" onClick={() => setCreateOpen(true)}>
                                + 提交故障
                            </Button>
                        </Space>
                    }
                >
                    <Table<Incident>
                        rowKey="id"
                        loading={listLoading}
                        columns={columns}
                        dataSource={incidentList?.items ?? []}
                        pagination={{
                            current: page,
                            pageSize,
                            total: incidentList?.total ?? 0,
                            showTotal: (total) => `共 ${total} 条故障记录`,
                            onChange: (nextPage) => setPage(nextPage),
                        }}
                    />
                </Card>
            </Content>

            {/* 提交新故障弹窗 */}
            <Modal
                title="提交新 IT 故障"
                open={createOpen}
                onCancel={() => setCreateOpen(false)}
                onOk={() => createForm.submit()}
                confirmLoading={createMutation.isPending}
                okText="提交故障"
                cancelText="取消"
            >
                <Form<CreateIncidentPayload>
                    form={createForm}
                    layout="vertical"
                    initialValues={{ severity: "medium" }}
                    onFinish={(values) => createMutation.mutate(values)}
                >
                    <Form.Item
                        label="故障标题"
                        name="title"
                        rules={[
                            { required: true, message: "请输入故障标题" },
                            { min: 2, message: "标题至少 2 个字" },
                        ]}
                    >
                        <Input placeholder="例如：ERP 系统无法登录，提示连接超时" />
                    </Form.Item>

                    <Form.Item label="涉及服务（可选）" name="service_name">
                        <Input placeholder="例如：erp-service / order-db" />
                    </Form.Item>

                    <Form.Item label="严重等级" name="severity">
                        <Select
                            options={Object.entries(SEVERITY_MAP).map(([value, info]) => ({
                                value,
                                label: info.text,
                            }))}
                        />
                    </Form.Item>

                    <Form.Item
                        label="故障详细描述"
                        name="description"
                        rules={[
                            { required: true, message: "请描述具体故障现象" },
                            { min: 5, message: "描述至少 5 个字，方便排查" },
                        ]}
                    >
                        <Input.TextArea
                            rows={4}
                            placeholder="请写明报错信息、发生时间、影响范围等细节"
                        />
                    </Form.Item>
                </Form>
            </Modal>

            {/* 故障详情抽屉 */}
            <Drawer
                title={incidentDetail ? `故障详情 · ${incidentDetail.incident_no}` : "故障详情"}
                open={Boolean(selectedIncidentId)}
                onClose={() => setSelectedIncidentId(null)}
                size="large"
            >
                {detailLoading || !incidentDetail ? (
                    <div style={{ textAlign: "center", padding: 40 }}>
                        <Spin />
                    </div>
                ) : (
                    <Space direction="vertical" size="large" style={{ width: "100%" }}>
                        <Descriptions bordered column={1} size="small">
                            <Descriptions.Item label="故障单号">
                                <Text code>{incidentDetail.incident_no}</Text>
                            </Descriptions.Item>
                            <Descriptions.Item label="标题">{incidentDetail.title}</Descriptions.Item>
                            <Descriptions.Item label="涉及服务">
                                {incidentDetail.service_name || "未指定"}
                            </Descriptions.Item>
                            <Descriptions.Item label="严重等级">
                                <Tag color={SEVERITY_MAP[incidentDetail.severity].color}>
                                    {SEVERITY_MAP[incidentDetail.severity].text}
                                </Tag>
                            </Descriptions.Item>
                            <Descriptions.Item label="当前状态">
                                <Tag color={STATUS_MAP[incidentDetail.status].color}>
                                    {STATUS_MAP[incidentDetail.status].text}
                                </Tag>
                            </Descriptions.Item>
                            <Descriptions.Item label="故障描述">
                                <div style={{ whiteSpace: "pre-wrap" }}>{incidentDetail.description}</div>
                            </Descriptions.Item>
                            <Descriptions.Item label="诊断摘要">
                                {incidentDetail.diagnosis_summary || (
                                    <Text type="secondary">暂无诊断记录（后续接入 AI Agent 自动生成）</Text>
                                )}
                            </Descriptions.Item>
                            <Descriptions.Item label="提交时间">
                                {formatDateTime(incidentDetail.created_at)}
                            </Descriptions.Item>
                            <Descriptions.Item label="最后更新">
                                {formatDateTime(incidentDetail.updated_at)}
                            </Descriptions.Item>
                        </Descriptions>

                        {canEditIncident && (
                            <Card size="small" title="运维处理更新（仅工程师/管理员可见）">
                                <Form<UpdateIncidentPayload>
                                    form={updateForm}
                                    layout="vertical"
                                    onFinish={(values) =>
                                        updateMutation.mutate({
                                            id: incidentDetail.id,
                                            payload: values,
                                        })
                                    }
                                >
                                    <Form.Item label="处理状态" name="status">
                                        <Select
                                            options={Object.entries(STATUS_MAP).map(([value, info]) => ({
                                                value,
                                                label: info.text,
                                            }))}
                                        />
                                    </Form.Item>
                                    <Form.Item label="严重等级" name="severity">
                                        <Select
                                            options={Object.entries(SEVERITY_MAP).map(([value, info]) => ({
                                                value,
                                                label: info.text,
                                            }))}
                                        />
                                    </Form.Item>
                                    <Form.Item label="涉及服务" name="service_name">
                                        <Input />
                                    </Form.Item>
                                    <Form.Item label="诊断摘要" name="diagnosis_summary">
                                        <Input.TextArea rows={3} />
                                    </Form.Item>
                                    <Button
                                        type="primary"
                                        htmlType="submit"
                                        loading={updateMutation.isPending}
                                    >
                                        保存更新
                                    </Button>
                                </Form>
                            </Card>
                        )}
                    </Space>
                )}
            </Drawer>
        </Layout>
    );
}