#!/usr/bin/env python3
"""
Swagger API文档生成
"""

from flask import Blueprint, jsonify

# 简化版Swagger，不依赖flask-swagger-ui


def get_swagger_spec():
    """生成Swagger规范"""
    
    spec = {
        "openapi": "3.0.0",
        "info": {
            "title": "AI论文研究管理系统 API",
            "description": "提供论文管理、分析、统计等功能的RESTful API",
            "version": "2.0.0",
            "contact": {
                "name": "API Support"
            }
        },
        "servers": [
            {
                "url": "http://localhost:5002",
                "description": "开发服务器"
            }
        ],
        "tags": [
            {"name": "论文管理", "description": "论文CRUD操作"},
            {"name": "分析", "description": "论文分析和报告生成"},
            {"name": "统计", "description": "统计信息"},
            {"name": "认证", "description": "API密钥管理"},
            {"name": "批量处理", "description": "批量分析任务"}
        ],
        "components": {
            "securitySchemes": {
                "ApiKeyAuth": {
                    "type": "apiKey",
                    "in": "header",
                    "name": "X-API-Key"
                }
            },
            "schemas": {
                "Paper": {
                    "type": "object",
                    "properties": {
                        "id": {"type": "string", "example": "2412.20993"},
                        "title": {"type": "string", "example": "AgentScope: A Flexible Framework"},
                        "authors": {"type": "array", "items": {"type": "string"}},
                        "summary": {"type": "string"},
                        "score": {"type": "integer", "minimum": 0, "maximum": 100},
                        "published": {"type": "string", "format": "date"},
                        "github_url": {"type": "string", "format": "uri"},
                        "arxiv_url": {"type": "string", "format": "uri"},
                        "primary_category": {"type": "string"},
                        "status": {"type": "string", "enum": ["todo", "reading", "completed"]},
                        "is_favorite": {"type": "boolean"}
                    }
                },
                "Statistics": {
                    "type": "object",
                    "properties": {
                        "total": {"type": "integer"},
                        "with_github": {"type": "integer"},
                        "todo": {"type": "integer"},
                        "reading": {"type": "integer"},
                        "completed": {"type": "integer"},
                        "categories": {"type": "object"}
                    }
                },
                "Error": {
                    "type": "object",
                    "properties": {
                        "error": {"type": "string"},
                        "message": {"type": "string"}
                    }
                }
            }
        },
        "paths": {
            "/health": {
                "get": {
                    "tags": ["系统"],
                    "summary": "健康检查",
                    "responses": {
                        "200": {
                            "description": "系统健康",
                            "content": {
                                "application/json": {
                                    "example": {
                                        "status": "healthy",
                                        "database": "connected",
                                        "total_papers": 4374
                                    }
                                }
                            }
                        }
                    }
                }
            },
            "/api/papers": {
                "get": {
                    "tags": ["论文管理"],
                    "summary": "获取论文列表",
                    "parameters": [
                        {"name": "status", "in": "query", "schema": {"type": "string", "enum": ["todo", "reading", "completed"]}},
                        {"name": "category", "in": "query", "schema": {"type": "string"}},
                        {"name": "min_score", "in": "query", "schema": {"type": "integer", "default": 0}},
                        {"name": "favorited", "in": "query", "schema": {"type": "boolean"}},
                        {"name": "limit", "in": "query", "schema": {"type": "integer", "default": 100}},
                        {"name": "offset", "in": "query", "schema": {"type": "integer", "default": 0}}
                    ],
                    "responses": {
                        "200": {
                            "description": "成功",
                            "content": {
                                "application/json": {
                                    "schema": {
                                        "type": "object",
                                        "properties": {
                                            "papers": {"type": "array", "items": {"$ref": "#/components/schemas/Paper"}},
                                            "count": {"type": "integer"}
                                        }
                                    }
                                }
                            }
                        }
                    }
                }
            },
            "/api/papers/{paper_id}": {
                "get": {
                    "tags": ["论文管理"],
                    "summary": "获取单篇论文",
                    "parameters": [
                        {"name": "paper_id", "in": "path", "required": True, "schema": {"type": "string"}}
                    ],
                    "responses": {
                        "200": {
                            "description": "成功",
                            "content": {
                                "application/json": {
                                    "schema": {"$ref": "#/components/schemas/Paper"}
                                }
                            }
                        },
                        "404": {
                            "description": "未找到",
                            "content": {
                                "application/json": {
                                    "schema": {"$ref": "#/components/schemas/Error"}
                                }
                            }
                        }
                    }
                }
            },
            "/api/papers/{paper_id}/status": {
                "put": {
                    "tags": ["论文管理"],
                    "summary": "更新论文状态",
                    "security": [{"ApiKeyAuth": []}],
                    "parameters": [
                        {"name": "paper_id", "in": "path", "required": True, "schema": {"type": "string"}}
                    ],
                    "requestBody": {
                        "required": True,
                        "content": {
                            "application/json": {
                                "schema": {
                                    "type": "object",
                                    "properties": {
                                        "status": {"type": "string", "enum": ["todo", "reading", "completed"]}
                                    }
                                }
                            }
                        }
                    },
                    "responses": {
                        "200": {"description": "成功"},
                        "401": {"description": "未授权"},
                        "404": {"description": "未找到"}
                    }
                }
            },
            "/api/stats": {
                "get": {
                    "tags": ["统计"],
                    "summary": "获取统计信息",
                    "responses": {
                        "200": {
                            "description": "成功",
                            "content": {
                                "application/json": {
                                    "schema": {"$ref": "#/components/schemas/Statistics"}
                                }
                            }
                        }
                    }
                }
            },
            "/api/batch/analyze": {
                "post": {
                    "tags": ["批量处理"],
                    "summary": "启动批量分析",
                    "security": [{"ApiKeyAuth": []}],
                    "requestBody": {
                        "content": {
                            "application/json": {
                                "schema": {
                                    "type": "object",
                                    "properties": {
                                        "min_score": {"type": "integer", "default": 80},
                                        "max_count": {"type": "integer", "default": 100},
                                        "workers": {"type": "integer", "default": 3}
                                    }
                                }
                            }
                        }
                    },
                    "responses": {
                        "200": {"description": "分析已启动"}
                    }
                }
            },
            "/api/batch/progress": {
                "get": {
                    "tags": ["批量处理"],
                    "summary": "获取批量分析进度",
                    "responses": {
                        "200": {
                            "description": "进度信息",
                            "content": {
                                "application/json": {
                                    "example": {
                                        "total": 100,
                                        "completed": 45,
                                        "failed": 2,
                                        "processing": 3,
                                        "pending": 50,
                                        "success_rate": 95.74
                                    }
                                }
                            }
                        }
                    }
                }
            }
        }
    }
    
    return spec
