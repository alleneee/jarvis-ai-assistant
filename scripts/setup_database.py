"""数据库设置脚本 - 创建 jarvis 数据库并启用 pgvector 扩展."""

import asyncio
import sys

import asyncpg


async def setup_database():
    """设置数据库."""
    print("=" * 60)
    print("Jarvis Database Setup")
    print("=" * 60)

    # 尝试连接到默认的 postgres 数据库
    print("\n1. 连接到 PostgreSQL...")
    try:
        # 连接到默认数据库
        conn = await asyncpg.connect(
            host="localhost",
            port=5432,
            user="niko",  # macOS 默认用户
            database="postgres",
        )
        print("✅ 成功连接到 PostgreSQL")

        # 检查 jarvis 数据库是否存在
        print("\n2. 检查 jarvis 数据库...")
        result = await conn.fetchval(
            "SELECT 1 FROM pg_database WHERE datname = 'jarvis'"
        )

        if result:
            print("✅ jarvis 数据库已存在")
        else:
            print("📝 创建 jarvis 数据库...")
            # 创建数据库（不能在事务中执行）
            await conn.execute("CREATE DATABASE jarvis")
            print("✅ jarvis 数据库创建成功")

        await conn.close()

    except asyncpg.exceptions.InvalidPasswordError:
        print("❌ 密码错误")
        print("提示: 请修改脚本中的用户名和密码")
        return False
    except asyncpg.exceptions.InvalidCatalogNameError:
        print("❌ 数据库 'postgres' 不存在")
        print("提示: 请确认 PostgreSQL 安装正确")
        return False
    except Exception as e:
        print(f"❌ 连接失败: {e}")
        print("\n可能的原因:")
        print("1. PostgreSQL 服务未启动")
        print("2. 端口不是默认的 5432")
        print("3. 用户名不正确")
        print("\n请检查:")
        print("- 运行: brew services list")
        print("- 或者: pg_isready")
        return False

    # 连接到 jarvis 数据库
    print("\n3. 连接到 jarvis 数据库...")
    try:
        conn = await asyncpg.connect(
            host="localhost",
            port=5432,
            user="niko",
            database="jarvis",
        )
        print("✅ 成功连接到 jarvis 数据库")

        # 检查 pgvector 扩展
        print("\n4. 检查 pgvector 扩展...")
        result = await conn.fetchval(
            "SELECT 1 FROM pg_extension WHERE extname = 'vector'"
        )

        if result:
            print("✅ pgvector 扩展已启用")
        else:
            print("📝 启用 pgvector 扩展...")
            try:
                await conn.execute("CREATE EXTENSION vector")
                print("✅ pgvector 扩展启用成功")
            except Exception as e:
                print(f"❌ 启用 pgvector 失败: {e}")
                print("\npgvector 未安装，请安装:")
                print("brew install pgvector")
                print("或者按照官方文档安装: https://github.com/pgvector/pgvector")
                await conn.close()
                return False

        # 验证 pgvector
        print("\n5. 验证 pgvector 功能...")
        try:
            # 创建测试表
            await conn.execute("""
                CREATE TABLE IF NOT EXISTS test_vectors (
                    id SERIAL PRIMARY KEY,
                    embedding vector(3)
                )
            """)

            # 插入测试数据（pgvector 需要字符串格式）
            await conn.execute(
                "INSERT INTO test_vectors (embedding) VALUES ($1::vector)",
                "[1.0, 2.0, 3.0]",
            )

            # 查询测试
            result = await conn.fetchval(
                "SELECT embedding FROM test_vectors LIMIT 1"
            )

            # 清理测试表
            await conn.execute("DROP TABLE test_vectors")

            print(f"✅ pgvector 功能正常 (测试向量: {result})")

        except Exception as e:
            print(f"❌ pgvector 测试失败: {e}")
            await conn.close()
            return False

        # 检查 Memory V2 表是否存在
        print("\n6. 检查 Memory V2 表...")
        result = await conn.fetchval(
            "SELECT COUNT(*) FROM information_schema.tables "
            "WHERE table_name IN ('long_term_memories', 'memory_history')"
        )

        if result == 2:
            print("✅ Memory V2 表已存在")
        else:
            print("📝 Memory V2 表将在应用启动时自动创建")

        await conn.close()

        print("\n" + "=" * 60)
        print("✅ 数据库设置完成！")
        print("=" * 60)
        print("\n下一步:")
        print("1. 运行应用: uvicorn app.main:app --reload")
        print("2. Memory V2 会在首次使用时自动创建表")
        print("3. 查看日志确认: 'Memory V2 initialized successfully'")
        print()

        return True

    except Exception as e:
        print(f"❌ 连接 jarvis 数据库失败: {e}")
        return False


if __name__ == "__main__":
    success = asyncio.run(setup_database())
    sys.exit(0 if success else 1)
