
document.addEventListener("DOMContentLoaded", () => {
    const applicationsContainer =
        document.getElementById("applicationsContainer");

    const applicantsContainer =
        document.getElementById("applicantsContainer");

    const applyForm = document.getElementById("applyForm");

    function showMessage(container, message) {
        if (container) {
            container.textContent = message;
        }
    }

    function addText(parent, tag, value) {
        const element = document.createElement(tag);
        element.textContent = value ?? "";
        parent.appendChild(element);
    }

    // Candidate: submit a job application
    if (applyForm) {
        applyForm.addEventListener("submit", async event => {
            event.preventDefault();

            const button = applyForm.querySelector('button[type="submit"]');
            const originalText = button?.textContent;

            if (button) {
                button.disabled = true;
                button.textContent = "Submitting...";
            }

            try {
                const params = new URLSearchParams(window.location.search);
                const jobId = Number(
                    applyForm.elements.job_id?.value || params.get("id")
                );

                if (!Number.isInteger(jobId) || jobId <= 0) {
                    throw new Error("A valid job ID is required.");
                }

                const coverLetter =
                    applyForm.elements.cover_letter?.value.trim() || "";

                const payload = { job_id: jobId };

                if (coverLetter) {
                    payload.cover_letter = coverLetter;
                }

                await api.post("/api/v1/applications", payload);

                alert("Application submitted successfully!");
                applyForm.reset();

            } catch (error) {
                alert(error.message);
            } finally {
                if (button) {
                    button.disabled = false;
                    button.textContent = originalText || "Apply";
                }
            }
        });
    }

    // Candidate: view their applications
    async function loadMyApplications() {
        if (!applicationsContainer) return;

        showMessage(applicationsContainer, "Loading applications...");

        try {
            const data = await api.get(
                "/api/v1/applications/my-applications"
            );

            const applications = Array.isArray(data)
                ? data
                : data.applications || [];

            applicationsContainer.replaceChildren();

            if (!applications.length) {
                showMessage(
                    applicationsContainer,
                    "You have not applied for any jobs yet."
                );
                return;
            }

            applications.forEach(application => {
                const card = document.createElement("article");
                card.className = "application-card";

                addText(card, "h3",
                    application.job_title || `Job #${application.job_id}`);

                addText(card, "p",
                    `Status: ${application.status || "Pending"}`);

                if (application.created_at) {
                    addText(card, "p",
                        `Applied: ${new Date(application.created_at).toLocaleDateString()}`);
                }

                applicationsContainer.appendChild(card);
            });

        } catch (error) {
            showMessage(applicationsContainer, error.message);
        }
    }

    loadMyApplications();

    // Recruiter: view received applications
    async function loadApplicants() {
        if (!applicantsContainer) return;

        showMessage(applicantsContainer, "Loading applicants...");

        try {
            const data = await api.get("/api/v1/applications/received");

            const applications = Array.isArray(data)
                ? data
                : data.applications || [];

            applicantsContainer.replaceChildren();

            if (!applications.length) {
                showMessage(applicantsContainer, "No applications received yet.");
                return;
            }

            applications.forEach(application => {
                const card = document.createElement("article");
                card.className = "applicant-card";

                addText(card, "h3",
                    application.candidate_name ||
                    application.full_name ||
                    application.email ||
                    `Application #${application.id}`);

                addText(card, "p",
                    `Job: ${application.job_title || application.job_id}`);

                addText(card, "p",
                    `Status: ${application.status || "Pending"}`);

                if (application.cover_letter) {
                    addText(card, "p",
                        `Cover letter: ${application.cover_letter}`);
                }

                const select = document.createElement("select");

                [
                    "pending",
                    "reviewing",
                    "shortlisted",
                    "rejected",
                    "accepted"
                ].forEach(status => {
                    const option = document.createElement("option");
                    option.value = status;
                    option.textContent = status.charAt(0).toUpperCase() +
                        status.slice(1);
                    option.selected = application.status === status;
                    select.appendChild(option);
                });

                const updateButton = document.createElement("button");
                updateButton.type = "button";
                updateButton.textContent = "Update Status";

                updateButton.addEventListener("click", async () => {
                    updateButton.disabled = true;

                    try {
                        await api.put(
                            `/api/v1/applications/${application.id}/status`,
                            { status: select.value }
                        );

                        alert("Application status updated.");
                        loadApplicants();

                    } catch (error) {
                        alert(error.message);
                    } finally {
                        updateButton.disabled = false;
                    }
                });

                card.append(select, updateButton);
                applicantsContainer.appendChild(card);
            });

        } catch (error) {
            showMessage(applicantsContainer, error.message);
        }
    }

    loadApplicants();
});
