
document.addEventListener("DOMContentLoaded", () => {
    // Load public job listings
    const jobsContainer = document.getElementById("jobsContainer");
    const searchInput = document.getElementById("jobSearch");
    const locationInput = document.getElementById("locationSearch");

    let allJobs = [];

    function showMessage(container, message) {
        if (container) {
            container.textContent = message;
        }
    }

    function createJobCard(job) {
        const card = document.createElement("article");
        card.className = "job-card";

        const title = document.createElement("h3");
        title.textContent = job.title || "Untitled position";

        const company = document.createElement("p");
        company.textContent = job.company_name || job.company || "Company";

        const location = document.createElement("p");
        location.textContent = job.location || "Location not specified";

        const type = document.createElement("p");
        type.textContent = job.job_type || "Job type not specified";

        const description = document.createElement("p");
        description.textContent = job.description || "";

        const link = document.createElement("a");
        link.href = `/job-details.html?id=${encodeURIComponent(job.id)}`;
        link.textContent = "View Details";

        card.append(title, company, location, type, description, link);
        return card;
    }

    function displayJobs(jobs) {
        if (!jobsContainer) return;

        jobsContainer.replaceChildren();

        if (!jobs.length) {
            showMessage(jobsContainer, "No jobs found.");
            return;
        }

        jobs.forEach(job => {
            jobsContainer.appendChild(createJobCard(job));
        });
    }

    function filterJobs() {
        const keyword = searchInput?.value.trim().toLowerCase() || "";
        const location = locationInput?.value.trim().toLowerCase() || "";

        const filtered = allJobs.filter(job => {
            const searchableText = [
                job.title,
                job.description,
                job.company_name,
                job.company,
                job.job_type
            ].join(" ").toLowerCase();

            const jobLocation = (job.location || "").toLowerCase();

            return searchableText.includes(keyword) &&
                jobLocation.includes(location);
        });

        displayJobs(filtered);
    }

    async function loadJobs() {
        if (!jobsContainer) return;

        showMessage(jobsContainer, "Loading jobs...");

        try {
            const data = await api.get("/api/v1/jobs");
            allJobs = Array.isArray(data) ? data : data.jobs || [];
            displayJobs(allJobs);
        } catch (error) {
            showMessage(jobsContainer, error.message);
        }
    }

    if (jobsContainer) {
        loadJobs();

        searchInput?.addEventListener("input", filterJobs);
        locationInput?.addEventListener("input", filterJobs);
    }

    // Load individual job details
    const jobDetailsContainer = document.getElementById("jobDetails");

    async function loadJobDetails() {
        if (!jobDetailsContainer) return;

        const params = new URLSearchParams(window.location.search);
        const jobId = params.get("id");

        if (!jobId) {
            showMessage(jobDetailsContainer, "No job ID was provided.");
            return;
        }

        showMessage(jobDetailsContainer, "Loading job details...");

        try {
            const job = await api.get(
                `/api/v1/jobs/${encodeURIComponent(jobId)}`
            );

            jobDetailsContainer.replaceChildren();

            const fields = [
                ["title", "Job Title"],
                ["company_name", "Company"],
                ["location", "Location"],
                ["job_type", "Job Type"],
                ["salary_min", "Minimum Salary"],
                ["salary_max", "Maximum Salary"],
                ["description", "Description"],
                ["requirements", "Requirements"]
            ];

            fields.forEach(([key, label]) => {
                if (job[key] !== null && job[key] !== undefined && job[key] !== "") {
                    const section = document.createElement("section");
                    const heading = document.createElement("h3");
                    const value = document.createElement("p");

                    heading.textContent = label;
                    value.textContent = Array.isArray(job[key])
                        ? job[key].join(", ")
                        : job[key];

                    section.append(heading, value);
                    jobDetailsContainer.appendChild(section);
                }
            });

        } catch (error) {
            showMessage(jobDetailsContainer, error.message);
        }
    }

    loadJobDetails();

    // Recruiter job posting
    const postJobForm = document.getElementById("postJobForm");

    if (postJobForm) {
        postJobForm.addEventListener("submit", async event => {
            event.preventDefault();

            const button = postJobForm.querySelector('button[type="submit"]');
            const originalText = button?.textContent;

            if (button) {
                button.disabled = true;
                button.textContent = "Publishing...";
            }

            try {
                const payload = {
                    title: postJobForm.elements.title.value.trim(),
                    description: postJobForm.elements.description.value.trim(),
                    requirements: postJobForm.elements.requirements?.value.trim() || null,
                    location: postJobForm.elements.location?.value.trim() || null,
                    job_type: postJobForm.elements.job_type?.value || null,
                    salary_min: postJobForm.elements.salary_min?.value
                        ? Number(postJobForm.elements.salary_min.value)
                        : null,
                    salary_max: postJobForm.elements.salary_max?.value
                        ? Number(postJobForm.elements.salary_max.value)
                        : null
                };

                const result = await api.post("/api/v1/jobs", payload);

                alert(result.message || "Job posted successfully!");
                postJobForm.reset();

            } catch (error) {
                alert(error.message);
            } finally {
                if (button) {
                    button.disabled = false;
                    button.textContent = originalText || "Post Job";
                }
            }
        });
    }
});
