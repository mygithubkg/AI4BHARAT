import boto3
from app.core.config import settings

class R2Client:
    def __init__(self):
        self.s3_client = boto3.client(
            service_name="s3",
            endpoint_url=f"https://{settings.r2_account_id}.r2.cloudflarestorage.com",
            aws_access_key_id=settings.r2_access_key_id,
            aws_secret_access_key=settings.r2_secret_access_key,
            region_name="auto",
        )

    def upload_pdf(self, local_path: str, object_key: str) -> str:
        self.s3_client.upload_file(local_path, settings.r2_bucket_name, object_key, ExtraArgs={'ContentType': 'application/pdf'})
        return object_key

    def generate_presigned_url(self, object_key: str, expires_in: int = 3600) -> str:
        return self.s3_client.generate_presigned_url('get_object', Params={'Bucket': settings.r2_bucket_name, 'Key': object_key}, ExpiresIn=expires_in)

# USAGE EXAMPLE:
# r2 = R2Client()
# key = r2.upload_pdf("/tmp/file.pdf", "judgments/case_1/f.pdf")
