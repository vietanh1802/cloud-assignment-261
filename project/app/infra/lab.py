"""Demo Lab: Lambda đọc và reset dữ liệu của cả ba stage (bảng của stage nào vẫn nằm ở stack đó)."""

from stages import StageStack


class LabStack(StageStack):
    def __init__(self, scope, construct_id, *, stages, **kwargs):
        super().__init__(scope, construct_id, **kwargs)
        self.functions = {}
        s3 = stages["stage3"]
        env = {f"{name.upper()}_{k}_TABLE": t.table_name for name, st in stages.items() for k, t in st.tables.items()}
        env.update(STAGE3_QUEUE_URL=s3.queue.queue_url, STAGE3_DLQ_URL=s3.dlq.queue_url,
                   LAB_TABLE=s3.tables["CONFIG"].table_name)

        lab = self.function("lab", env, timeout=30)
        for st in stages.values():
            for t in st.tables.values():
                t.grant_read_write_data(lab)
        s3.queue.grant_purge(lab)
        s3.dlq.grant_consume_messages(lab)
        for q in (s3.queue, s3.dlq):
            q.grant(lab, "sqs:GetQueueAttributes")
        self.outputs()
