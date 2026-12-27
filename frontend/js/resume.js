
document.addEventListener("DOMContentLoaded", () => {
    const uploadForm = document.getElementById("resumeUploadForm");
    const analyzeButton = document.getElementById("analyzeResumeBtn");
    const resultContainer = document.getElementById("resumeAnalysisResult");
    const resumeFile = document.getElementById("resumeFile");
    const resumeLink = document.getElementById("resumeLink");

    function showMessage(container, message, isError = false) {
        if (!container) return;

        container.textContent = message;
        container.style.color = isError ? "#dc2626" : "#166534";
    }

    // Upload candidate resume
    if (uploadForm) {
        uploadForm.addEventListener("submit", async event => {
            event.preventDefault();

            const button = uploadForm.querySelector('button[type="submit"]');
            const originalText = button?.textContent;

            try {
                const file = resumeFile?.files?.[0];

                if (!file) {
                    throw new Error("Please select a resume file.");
                }

                const allowedTypes = [
                    "application/pdf",
                    "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
                ];

                if (!allowedTypes.includes(file.type)) {
                    throw new Error("Only PDF and DOCX files are allowed.");
                }

                if (file.size > 7 * 1024 * 1024) {
                    throw new Error("File size must not exceed 7 MB.");
                }

                const formData = new FormData();
                formData.append("file", file);

                if (button) {
                    button.disabled = true;
                    button.textContent = "Uploading...";
                }

                const result = await api.post(
                    "/api/v1/users/upload-resume",
                    formData
                );

                showMessage(
                    resultContainer,
                    result.message || "Resume uploaded successfully."
                );

                uploadForm.reset();

            } catch (error) {
                showMessage(resultContainer, error.message, true);
            } finally {
                if (button) {
                    button.disabled = false;
                    button.textContent = originalText || "Upload Resume";
                }
            }
        });
    }

    // Get signed resume URL
    async function loadResumeLink() {
        if (!resumeLink) return;

        try {
            const data = await api.get("/api/v1/users/resume");
            const url = data.signed_url || data.resume_url || data.url;

            if (!url) {
                resumeLink.textContent = "No resume URL available.";
                return;
            }

            resumeLink.href = url;
            resumeLink.textContent = "View Uploaded Resume";
            resumeLink.target = "_blank";
            resumeLink.rel = "noopener noreferrer";

        } catch (error) {
            resumeLink.textContent = error.message;
        }
    }

    loadResumeLink();

    // AI resume analysis
    if (analyzeButton) {
        analyzeButton.addEventListener("click", async () => {
            const originalText = analyzeButton.textContent;

            try {
                analyzeButton.disabled = true;
                analyzeButton.textContent = "Analyzing Resume...";

                showMessage(resultContainer, "AI is analyzing your resume...");

                const data = await api.post(
                    "/api/v1/ai/analyze-resume",
                    {}
                );

                const result = data.result;

                if (!result) {
                    showMessage(
                        resultContainer,
                        data.message || "Analysis completed, but no result was returned."
                    );
                    return;
                }

                resultContainer.replaceChildren();

                const heading = document.createElement("h3");
                heading.textContent = "AI Resume Analysis";
                resultContainer.appendChild(heading);

                function addSection(title, value) {
                    if (!value) return;

                    const section = document.createElement("section");
                    const sectionHeading = document.createElement("h4");
                    const content = document.createElement("p");

                    sectionHeading.textContent = title;
                    content.textContent = Array.isArray(value)
                        ? value.join(", ")
                        : typeof value === "object"
                            ? JSON.stringify(value, null, 2)
                            : String(value);

                    section.append(sectionHeading, content);
                    resultContainer.appendChild(section);
                }

                Object.entries(result).forEach(([key, value]) => {
                    const title = key
                        .replace(/_/g, " ")
                        .replace(/\b\w/g, char => char.toUpperCase());

                    addSection(title, value);
                });

            } catch (error) {
                showMessage(resultContainer, error.message, true);
            } finally {
                analyzeButton.disabled = false;
                analyzeButton.textContent = originalText || "Analyze Resume";
            }
        });
    }
});
