import os, time
from typing import Optional
from azure.ai.projects import AIProjectClient
from azure.identity import DefaultAzureCredential
from azure.ai.agents import AgentsClient
from azure.ai.agents.models import DeepResearchTool, MessageRole, ThreadMessage


def fetch_and_print_new_agent_response(
    thread_id: str,
    agents_client: AgentsClient,
    last_message_id: Optional[str] = None,
) -> Optional[str]:
    response = agents_client.messages.get_last_message_by_role(
        thread_id=thread_id,
        role=MessageRole.AGENT,
    )
    if not response or response.id == last_message_id:
        return last_message_id  # 新しい内容はありません

    print("\nエージェントの応答:")
    print("\n".join(t.text.value for t in response.text_messages))

    for ann in response.url_citation_annotations:
        print(f"参照URL: [{ann.url_citation.title}]({ann.url_citation.url})")

    return response.id


def create_research_summary(
    message: ThreadMessage,
    filepath: str = "research_summary.md",
) -> None:
    if not message:
        print("メッセージの内容がありません。リサーチサマリーを作成できません。")
        return

    with open(filepath, "w", encoding="utf-8") as fp:
        # Write text summary
        text_summary = "\n\n".join([t.text.value.strip() for t in message.text_messages])
        fp.write(text_summary)

        # ユニークなURL引用を出力（存在する場合）
        if message.url_citation_annotations:
            fp.write("\n\n## 参考文献\n")
            seen_urls = set()
            for ann in message.url_citation_annotations:
                url = ann.url_citation.url
                title = ann.url_citation.title or url
                if url not in seen_urls:
                    fp.write(f"- [{title}]({url})\n")
                    seen_urls.add(url)

    print(f"リサーチサマリーを '{filepath}' に書き込みました。")


project_client = AIProjectClient(
    endpoint=os.environ["PROJECT_ENDPOINT"],
    credential=DefaultAzureCredential(),
)

conn_id = project_client.connections.get(name=os.environ["BING_RESOURCE_NAME"]).id


# Initialize a Deep Research tool with Bing Connection ID and Deep Research model deployment name
deep_research_tool = DeepResearchTool(
    bing_grounding_connection_id=conn_id,
    deep_research_model=os.environ["DEEP_RESEARCH_MODEL_DEPLOYMENT_NAME"],
)

# Create Agent with the Deep Research tool and process Agent run
with project_client:
    with project_client.agents as agents_client:
        # Create a new agent that has the Deep Research tool attached.
        # NOTE: To add Deep Research to an existing agent, fetch it with `get_agent(agent_id)` and then,
        # update the agent with the Deep Research tool.
        agent = agents_client.create_agent(
            model=os.environ["MODEL_DEPLOYMENT_NAME"],
            name="my-agent",
            # システム指示（日本語）: エージェントの振る舞いを指定
            instructions=(
                "あなたは科学的調査を実行するエージェントです。ユーザーからの追加確認や"
                "質問は行わず、利用可能なツール（Deep Research / Bing Grounding）を用いて、"
                "指定されたトピックに関する最新の学術論文と主要な技術レポートを収集・要約してください。"
                "不明点がある場合は必要な仮定を1つの短い段落で明示した上で、仮定に基づいて調査を継続してください。"
            ),
            tools=deep_research_tool.definitions,
        )

        # [END create_agent_with_deep_research_tool]
        print(f"エージェントを作成しました。ID: {agent.id}")

        # Create thread for communication
        thread = agents_client.threads.create()
        print(f"スレッドを作成しました。ID: {thread.id}")

        # Create message to thread
        message = agents_client.messages.create(
            thread_id=thread.id,
            role="user",
            # ユーザーメッセージ（日本語）
            content=(
                "トピック: LLM\n"
                "期間: 過去1年（例: 2024-10-01 〜 2025-10-01）\n"
                "対象: 学術論文（査読済み）および主要な技術レポート\n"
                "出力: 日本語で、上記のエージェント指示に従った形式で要約と出典(URL付き)を提供してください。"
            ),
        )
        print(f"メッセージを作成しました。ID: {message.id}")

        print(
            "メッセージを処理します... 完了まで数分かかる場合があります。しばらくお待ちください。"
        )
        # Poll the run as long as run status is queued or in progress
        run = agents_client.runs.create(thread_id=thread.id, agent_id=agent.id)
        last_message_id = None
        while run.status in ("queued", "in_progress"):
            time.sleep(1)
            run = agents_client.runs.get(thread_id=thread.id, run_id=run.id)

            last_message_id = fetch_and_print_new_agent_response(
                thread_id=thread.id,
                agents_client=agents_client,
                last_message_id=last_message_id,
            )
            print(f"実行ステータス: {run.status}")

        print(f"実行が終了しました。ステータス: {run.status}, ID: {run.id}")

        if run.status == "failed":
            print(f"実行に失敗しました: {run.last_error}")

        # Fetch the final message from the agent in the thread and create a research summary
        final_message = agents_client.messages.get_last_message_by_role(
            thread_id=thread.id, role=MessageRole.AGENT
        )
        if final_message:
            create_research_summary(final_message)

        # Clean-up and delete the agent once the run is finished.
        # NOTE: Comment out this line if you plan to reuse the agent later.
        agents_client.delete_agent(agent.id)
        print("エージェントを削除しました")