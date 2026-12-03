"""Demo Lab: Lambda đọc và reset dữ liệu của cả ba stage (bảng của stage nào vẫn nằm ở stack đó)."""

from stages import StageStack


class LabStack(StageStack):
    def __init__(self, scope, construct_id, *, stages, test_key, **kwargs):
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

        # Mô phỏng: 20 Lambda sinh viên ảo gọi route kiểm thử qua HTTP API (địa chỉ API lấy từ request lúc chạy)
        student = self.function("lab-student", {"LAB_TABLE": s3.config.table_name, "TEST_KEY": test_key}, timeout=60,
                                reserved_concurrent_executions=20, retry_attempts=0)
        simulate = self.function("lab-simulate", {"LAB_TABLE": s3.config.table_name,
                                                  "STUDENT_FUNCTION": student.function_name})
        for fn in (student, simulate):
            s3.config.grant_read_write_data(fn)
        student.grant_invoke(simulate)
        self.outputs()
