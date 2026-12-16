FROM public.ecr.aws/lambda/python:3.12

# LanguageTool requires Java 17.
RUN dnf install -y java-17-amazon-corretto-headless && dnf clean all

# The download server requires a curl-style User-Agent.
ARG LT_VERSION=6.6
RUN python3 -c "import io, urllib.request, zipfile; req = urllib.request.Request('https://languagetool.org/download/LanguageTool-${LT_VERSION}.zip', headers={'User-Agent': 'curl/8.5.0'}); zipfile.ZipFile(io.BytesIO(urllib.request.urlopen(req).read())).extractall('/opt')" \
 && mv /opt/LanguageTool-${LT_VERSION} /opt/languagetool

COPY requirements.txt ${LAMBDA_TASK_ROOT}/
RUN pip install --no-cache-dir -r ${LAMBDA_TASK_ROOT}/requirements.txt

# Build the rating model assets with export_rating_model_onnx.py.
COPY model/ ${LAMBDA_TASK_ROOT}/model/
# Build the skill embedding assets with knowledge-base-pipeline/build_skill_embeddings.py.
COPY skill_embedding/ ${LAMBDA_TASK_ROOT}/skill_embedding/
COPY onnx_rating_model.py skill_embedding_model.py skill_matching.py match_resume_skills.py check_resume_link.py rate_language_quality.py read_resume_pdf.py assess_resume.py ${LAMBDA_TASK_ROOT}/

CMD ["assess_resume.handler"]