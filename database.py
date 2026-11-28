import asyncio
from collections import Counter
from cloud_db import supabase


async def init_db():
    await asyncio.to_thread(
        lambda: supabase.table("results")
        .select("id")
        .limit(1)
        .execute()
    )

    print("Supabase database connected!")


async def save_result(user_id, subject, topic, is_correct):
    data = {
        "user_id": int(user_id),
        "subject": subject,
        "topic": topic,
        "is_correct": int(is_correct)
    }

    await asyncio.to_thread(
        lambda: supabase.table("results")
        .insert(data)
        .execute()
    )


async def get_weak_topics(user_id):
    errors = Counter()
    offset = 0
    page_size = 500

    while True:
        response = await asyncio.to_thread(
            lambda: supabase.table("results")
            .select("subject,topic")
            .eq("user_id", int(user_id))
            .eq("is_correct", 0)
            .order("id")
            .range(offset, offset + page_size - 1)
            .execute()
        )

        rows = response.data

        for row in rows:
            errors[(row["subject"], row["topic"])] += 1

        if len(rows) < page_size:
            break

        offset += page_size

    return [
        (subject, topic, count)
        for (subject, topic), count
        in errors.most_common(5)
    ]