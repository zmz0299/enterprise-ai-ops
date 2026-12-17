/** 用户登录与注册页面（支持注册后自动登录进入故障中心）。 */

import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { Button, Card, Form, Input, Tabs, Typography, message } from "antd";

import { loginUser, registerUser } from "../api/auth";
import { TOKEN_STORAGE_KEY, getErrorMessage } from "../api/client";
import type { LoginPayload, RegisterPayload } from "../types/api";

const { Title, Text } = Typography;

export function LoginPage() {
    const navigate = useNavigate();
    // 控制登录和注册按钮的加载中状态（类似 Compose 的 isLoading state）
    const [submitting, setSubmitting] = useState(false);

    /** 提交登录表单：换取 JWT 并存入 localStorage 后跳转故障中心 */
    const handleLogin = async (values: LoginPayload) => {
        setSubmitting(true);
        try {
            const tokenRes = await loginUser(values);
            localStorage.setItem(TOKEN_STORAGE_KEY, tokenRes.access_token);
            message.success("登录成功");
            navigate("/incidents", { replace: true });
        } catch (error) {
            message.error(getErrorMessage(error, "登录失败，请检查邮箱和密码"));
        } finally {
            setSubmitting(false);
        }
    };

    /** 提交注册表单：注册成功后自动调用登录接口直接进入系统 */
    const handleRegister = async (values: RegisterPayload) => {
        setSubmitting(true);
        try {
            await registerUser(values);
            const tokenRes = await loginUser({
                email: values.email,
                password: values.password,
            });
            localStorage.setItem(TOKEN_STORAGE_KEY, tokenRes.access_token);
            message.success("注册并登录成功");
            navigate("/incidents", { replace: true });
        } catch (error) {
            message.error(getErrorMessage(error, "注册失败，请检查填写内容"));
        } finally {
            setSubmitting(false);
        }
    };

    return (
        <div
            style={{
                minHeight: "100vh",
                display: "flex",
                alignItems: "center",
                justifyContent: "center",
                background: "#f5f7fa",
                padding: 16,
            }}
        >
            <Card style={{ width: 420, boxShadow: "0 6px 20px rgba(0,0,0,0.08)" }}>
                <div style={{ textAlign: "center", marginBottom: 24 }}>
                    <Title level={3} style={{ marginBottom: 4 }}>
                        企业智能 IT 运维平台
                    </Title>
                    <Text type="secondary">Enterprise AI Operations & Incident Management</Text>
                </div>

                <Tabs
                    centered
                    defaultActiveKey="login"
                    items={[
                        {
                            key: "login",
                            label: "账号登录",
                            children: (
                                <Form<LoginPayload> layout="vertical" onFinish={handleLogin}>
                                    <Form.Item
                                        label="企业邮箱"
                                        name="email"
                                        rules={[
                                            { required: true, message: "请输入邮箱" },
                                            { type: "email", message: "请输入合法的邮箱格式" },
                                        ]}
                                    >
                                        <Input placeholder="例如：alice@corp.com" />
                                    </Form.Item>

                                    <Form.Item
                                        label="登录密码"
                                        name="password"
                                        rules={[{ required: true, message: "请输入密码" }]}
                                    >
                                        <Input.Password placeholder="请输入登录密码" />
                                    </Form.Item>

                                    <Form.Item style={{ marginBottom: 0 }}>
                                        <Button type="primary" htmlType="submit" block loading={submitting}>
                                            登录
                                        </Button>
                                    </Form.Item>
                                </Form>
                            ),
                        },
                        {
                            key: "register",
                            label: "员工注册",
                            children: (
                                <Form<RegisterPayload> layout="vertical" onFinish={handleRegister}>
                                    <Form.Item
                                        label="姓名"
                                        name="full_name"
                                        rules={[{ required: true, message: "请输入姓名" }]}
                                    >
                                        <Input placeholder="例如：张三" />
                                    </Form.Item>

                                    <Form.Item
                                        label="企业邮箱"
                                        name="email"
                                        rules={[
                                            { required: true, message: "请输入邮箱" },
                                            { type: "email", message: "请输入合法的邮箱格式" },
                                        ]}
                                    >
                                        <Input placeholder="例如：zhangsan@corp.com" />
                                    </Form.Item>

                                    <Form.Item
                                        label="设置密码（至少 8 位）"
                                        name="password"
                                        rules={[
                                            { required: true, message: "请输入密码" },
                                            { min: 8, message: "密码长度不能少于 8 位" },
                                        ]}
                                    >
                                        <Input.Password placeholder="至少 8 位字符" />
                                    </Form.Item>

                                    <Form.Item style={{ marginBottom: 0 }}>
                                        <Button type="primary" htmlType="submit" block loading={submitting}>
                                            注册并登录
                                        </Button>
                                    </Form.Item>
                                </Form>
                            ),
                        },
                    ]}
                />
            </Card>
        </div>
    );
}