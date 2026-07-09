document.addEventListener('DOMContentLoaded', () => {
    const form = document.getElementById('agent-form');
    const requestInput = document.getElementById('request-input');
    const submitBtn = document.getElementById('submit-btn');
    const chips = document.querySelectorAll('.chip');
    
    const systemStatusDot = document.getElementById('system-status-dot');
    const systemStatusText = document.getElementById('system-status-text');
    
    const executionCard = document.getElementById('execution-card');
    const previewCard = document.getElementById('preview-card');
    const progressBar = document.getElementById('execution-progress');
    const statusBannerText = document.getElementById('status-banner-text');
    const bannerSpinner = document.getElementById('banner-spinner');
    
    const timeline = document.getElementById('timeline');
    const docPreview = document.getElementById('doc-preview');
    const downloadBtn = document.getElementById('download-btn');
    
    let planSteps = [];
    let stepResults = {};

    // Chip click handling
    chips.forEach(chip => {
        chip.addEventListener('click', () => {
            requestInput.value = chip.getAttribute('data-request');
            requestInput.focus();
        });
    });

    // Handle Form Submit
    form.addEventListener('submit', async (e) => {
        e.preventDefault();
        const requestText = requestInput.value.trim();
        if (!requestText) return;

        // Reset UI
        submitBtn.disabled = true;
        submitBtn.querySelector('.btn-text').textContent = 'Processing...';
        
        systemStatusDot.className = 'status-dot active';
        systemStatusText.textContent = 'Agent Executing';
        
        executionCard.style.display = 'block';
        previewCard.style.display = 'block';
        
        progressBar.style.width = '0%';
        timeline.innerHTML = '';
        docPreview.innerHTML = `
            <div class="preview-placeholder">
                <svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"><path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/><polyline points="14 2 14 8 20 8"/></svg>
                <p>Waiting for synthesis step...</p>
            </div>
        `;
        
        downloadBtn.classList.add('disabled');
        downloadBtn.href = '#';

        // Show status banner
        bannerSpinner.style.display = 'inline-block';
        statusBannerText.textContent = 'Initiating agent run & analysis...';
        
        planSteps = [];
        stepResults = {};

        try {
            const response = await fetch('/agent/stream', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json'
                },
                body: JSON.stringify({ request: requestText })
            });

            if (!response.ok) {
                throw new Error(`HTTP error! status: ${response.status}`);
            }

            const reader = response.body.getReader();
            const decoder = new TextDecoder();
            let buffer = '';

            while (true) {
                const { value, done } = await reader.read();
                if (done) break;

                buffer += decoder.decode(value, { stream: true });
                const lines = buffer.split('\n\n');
                buffer = lines.pop(); // Keep the remaining incomplete line in buffer

                for (const line of lines) {
                    if (line.startsWith('data: ')) {
                        try {
                            const eventData = JSON.parse(line.substring(6));
                            handleAgentEvent(eventData);
                        } catch (err) {
                            console.error('Failed to parse SSE event:', line, err);
                        }
                    }
                }
            }
            
            // Finalize connection
            systemStatusDot.className = 'status-dot success';
            systemStatusText.textContent = 'Task Complete';
            bannerSpinner.style.display = 'none';
            statusBannerText.textContent = 'Document successfully generated!';

        } catch (error) {
            console.error('Error during execution stream:', error);
            systemStatusDot.className = 'status-dot idle';
            systemStatusText.textContent = 'Error';
            bannerSpinner.style.display = 'none';
            statusBannerText.textContent = `Error: ${error.message}`;
            
            // Show error details in timeline
            const errorStep = document.createElement('div');
            errorStep.className = 'step-card error';
            errorStep.style.borderColor = '#ef4444';
            errorStep.innerHTML = `
                <div class="step-header" style="color: #ef4444; cursor: default;">
                    <div class="step-info">
                        <span class="step-number" style="background: #ef4444; color: white; border-color: #ef4444;">!</span>
                        <span class="step-title" style="color: #ef4444; font-weight: 600;">Execution Outage</span>
                    </div>
                    <span class="step-status-icon">
                        <svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="10"></circle><line x1="12" y1="8" x2="12" y2="12"></line><line x1="12" y1="16" x2="12.01" y2="16"></line></svg>
                    </span>
                </div>
                <div class="step-details-inner" style="background: rgba(239, 68, 68, 0.05); color: #fca5a5;">
                    <p>${error.message}. Check backend console logs for additional debugging information.</p>
                </div>
            `;
            timeline.appendChild(errorStep);
        } finally {
            submitBtn.disabled = false;
            submitBtn.querySelector('.btn-text').textContent = 'Generate';
        }
    });

    // Handle Streaming Event Payload
    function handleAgentEvent(event) {
        switch (event.type) {
            case 'status':
                statusBannerText.textContent = event.message;
                break;
                
            case 'plan':
                planSteps = event.plan;
                renderPlanOutline(planSteps);
                break;
                
            case 'step_start':
                highlightActiveStep(event.index, event.step);
                break;
                
            case 'step_end':
                completeStep(event.index, event.step, event.result);
                break;
                
            case 'document_data':
                renderDocumentPreview(event.document_data, event.document_path);
                break;
                
            case 'error':
                throw new Error(event.message);
        }
    }

    // Render Initial Plan Outline
    function renderPlanOutline(steps) {
        timeline.innerHTML = '';
        steps.forEach((step, index) => {
            const stepEl = document.createElement('div');
            stepEl.className = 'step-card';
            stepEl.id = `step-node-${index}`;
            stepEl.innerHTML = `
                <div class="step-header">
                    <div class="step-info">
                        <span class="step-number">${index + 1}</span>
                        <span class="step-title">${step}</span>
                    </div>
                    <span class="step-status-icon">
                        <svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="10"></circle></svg>
                    </span>
                </div>
                <div class="step-details">
                    <div class="step-details-inner">
                        <h4>Findings & Details</h4>
                        <pre class="findings-text">Waiting for step execution to complete...</pre>
                    </div>
                </div>
            `;
            timeline.appendChild(stepEl);
        });
    }

    // Highlight Executing Step
    function highlightActiveStep(index, stepTitle) {
        const activeNode = document.getElementById(`step-node-${index}`);
        if (!activeNode) return;
        
        activeNode.classList.add('executing');
        statusBannerText.textContent = `Executing: ${stepTitle}`;
        
        // Update Status Icon to Spinner
        const iconContainer = activeNode.querySelector('.step-status-icon');
        iconContainer.innerHTML = `<span class="spinner"></span>`;
        
        // Smoothly adjust progress bar
        if (planSteps.length > 0) {
            const percentage = Math.round((index / planSteps.length) * 80); // Max 80% before final synthesis
            progressBar.style.width = `${percentage}%`;
        }

        activeNode.scrollIntoView({ behavior: 'smooth', block: 'nearest' });
    }

    // Complete Step and populate details
    function completeStep(index, stepTitle, result) {
        const activeNode = document.getElementById(`step-node-${index}`);
        if (!activeNode) return;
        
        activeNode.classList.remove('executing');
        activeNode.classList.add('completed');
        
        // Save findings
        stepResults[stepTitle] = result;
        
        // Update Icon to Checkmark
        const iconContainer = activeNode.querySelector('.step-status-icon');
        iconContainer.innerHTML = `
            <svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="var(--accent)" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round">
                <polyline points="20 6 9 17 4 12"></polyline>
            </svg>
        `;
        
        // Set Findings and Enable Toggling
        const findingsPre = activeNode.querySelector('.findings-text');
        findingsPre.textContent = result;
        
        const header = activeNode.querySelector('.step-header');
        header.addEventListener('click', () => {
            activeNode.classList.toggle('expanded');
        });
        
        // Auto expand completed step to reveal content immediately
        activeNode.classList.add('expanded');
        
        // Collapse previous steps to keep timeline tidy
        if (index > 0) {
            const prevNode = document.getElementById(`step-node-${index - 1}`);
            if (prevNode) {
                prevNode.classList.remove('expanded');
            }
        }
    }

    // Render synthesized document
    function renderDocumentPreview(docData, downloadUrl) {
        progressBar.style.width = '100%';
        docPreview.innerHTML = '';
        
        const sheet = document.createElement('div');
        sheet.className = 'doc-sheet';
        
        const titleEl = document.createElement('div');
        titleEl.className = 'doc-title';
        titleEl.textContent = docData.title || 'Untitled Document';
        sheet.appendChild(titleEl);
        
        const sections = docData.sections || [];
        sections.forEach(sec => {
            const secEl = document.createElement('div');
            secEl.className = 'doc-section';
            
            if (sec.heading) {
                const headingEl = document.createElement('div');
                headingEl.className = 'doc-heading';
                headingEl.textContent = sec.heading;
                secEl.appendChild(headingEl);
            }
            
            const paragraphs = sec.paragraphs || [];
            paragraphs.forEach(para => {
                const paraEl = document.createElement('p');
                paraEl.className = 'doc-paragraph';
                paraEl.textContent = para;
                secEl.appendChild(paraEl);
            });
            
            sheet.appendChild(secEl);
        });
        
        docPreview.appendChild(sheet);
        
        // Configure Download Button
        if (downloadUrl) {
            downloadBtn.classList.remove('disabled');
            downloadBtn.href = downloadUrl;
        }
    }
});
