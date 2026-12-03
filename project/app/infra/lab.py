"""Demo Lab: Lambda đọc và reset dữ liệu của cả ba stage (bảng của stage nào vẫn nằm ở stack đó)."""

from stages import StageStack


class LabStack(StageStack):
    def __init__(self, scope, construct_id, *, stages, **kwargs):
        super().__init__(scope, construct_id, **kwargs)
        self.functions = {}
        s3 = stages["stage3"]
        tables = {f"{stage}_{name}": t for stage, st in stages.items() for name, t in st.tables.items()}
        tables.update(stage3_Requests=s3.requests)
        env = {f"{k.upper()}_TABLE": t.table_name for k, t in tables.items()}  # STAGE1_COURSES_TABLE, ...
        env.update(STAGE3_QUEUE_URL=s3.queue.queue_url, STAGE3_DLQ_URL=s3.dlq.queue_url, LAB_TABLE=s3.config.table_name)

        lab = self.function("lab", env, timeout=30)
        for t in [*tables.values(), s3.config]:
            t.grant_read_write_data(lab)
        s3.queue.grant_purge(lab)
        s3.dlq.grant_consume_messages(lab)
        for q in (s3.queue, s3.dlq):
            q.grant(lab, "sqs:GetQueueAttributes")
        self.outputs()
