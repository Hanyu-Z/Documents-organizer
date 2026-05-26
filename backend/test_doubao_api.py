"""
豆包API测试脚本
测试ARK_API_KEY连接和embedding模型可用性
"""
import os
from openai import OpenAI

def test_doubao_api():
    # 初始化客户端
    client = OpenAI(
        api_key=os.environ.get("ARK_API_KEY"),
        base_url="https://ark.cn-beijing.volces.com/api/v3"
    )

    print("=" * 60)
    print("豆包API测试")
    print("=" * 60)

    # 检查API Key
    api_key = os.environ.get("ARK_API_KEY")
    if not api_key:
        print("❌ 错误: 未找到ARK_API_KEY环境变量")
        print("请设置环境变量: export ARK_API_KEY='your-key-here'")
        return False

    print(f"✅ API Key已设置: {api_key[:8]}...{api_key[-4:]}")

    try:
        # 测试连接 - 获取模型列表
        print("\n测试1: 获取可用模型列表...")
        models = client.models.list()
        print(f"✅ 连接成功! 找到 {len(models.data)} 个可用模型:")
        for model in models.data[:10]:  # 只显示前10个
            print(f"   - {model.id}")
        if len(models.data) > 10:
            print(f"   ... 还有 {len(models.data) - 10} 个模型")

        # 测试embedding模型
        print("\n测试2: 测试Embedding模型...")

        # 尝试常见的embedding模型名称
        embedding_models = [
            "seed-text-embedding",
            "seed-embedding",
            "text-embedding-v1",
            "embedding-v1"
        ]

        working_model = None
        for model_name in embedding_models:
            try:
                print(f"   尝试模型: {model_name}")
                response = client.embeddings.create(
                    model=model_name,
                    input=["测试文本"]
                )
                print(f"   ✅ 模型 {model_name} 可用!")
                print(f"   向量维度: {len(response.data[0].embedding)}")
                working_model = model_name
                break
            except Exception as e:
                print(f"   ❌ 模型 {model_name} 不可用: {str(e)[:50]}")

        if not working_model:
            # 尝试从模型列表中找embedding相关的
            print("\n   搜索embedding相关模型...")
            for model in models.data:
                if "embedding" in model.id.lower() or "seed" in model.id.lower():
                    try:
                        print(f"   尝试模型: {model.id}")
                        response = client.embeddings.create(
                            model=model.id,
                            input=["测试文本"]
                        )
                        print(f"   ✅ 模型 {model.id} 可用!")
                        print(f"   向量维度: {len(response.data[0].embedding)}")
                        working_model = model.id
                        break
                    except:
                        continue

        if working_model:
            print(f"\n✅ 推荐使用的embedding模型: {working_model}")

            # 测试实际文档向量化
            print("\n测试3: 测试实际文档向量化...")
            test_docs = [
                "这是一个关于深度学习的论文",
                "这是一份项目报告文档",
                "这是一个Python代码文件"
            ]

            response = client.embeddings.create(
                model=working_model,
                input=test_docs
            )

            print(f"✅ 成功生成 {len(response.data)} 个文档向量")
            print(f"   向量维度: {len(response.data[0].embedding)}")

            # 计算相似度
            import numpy as np
            vectors = [d.embedding for d in response.data]
            vectors = np.array(vectors)

            # 计算余弦相似度
            def cosine_sim(a, b):
                return np.dot(a, b) / (np.linalg.norm(a) * np.linalg.norm(b))

            print("\n   文档相似度矩阵:")
            for i in range(len(vectors)):
                for j in range(len(vectors)):
                    sim = cosine_sim(vectors[i], vectors[j])
                    print(f"   文档{i+1} vs 文档{j+1}: {sim:.3f}")
                print()

            return {
                "success": True,
                "embedding_model": working_model,
                "embedding_dim": len(response.data[0].embedding)
            }
        else:
            print("\n❌ 错误: 未找到可用的embedding模型")
            return {"success": False, "error": "No embedding model found"}

    except Exception as e:
        print(f"\n❌ API测试失败: {str(e)}")
        return {"success": False, "error": str(e)}

if __name__ == "__main__":
    result = test_doubao_api()
    print("\n" + "=" * 60)
    if result.get("success"):
        print("✅ 所有测试通过!")
        print(f"可使用的embedding模型: {result['embedding_model']}")
        print(f"向量维度: {result['embedding_dim']}")
    else:
        print("❌ 测试失败")
        print(f"错误信息: {result.get('error')}")
    print("=" * 60)
