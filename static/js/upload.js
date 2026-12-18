const Uploader = {
    files: [],

    init(dropZoneId, fileListId) {
        this.dropZone = document.getElementById(dropZoneId);
        this.fileListEl = document.getElementById(fileListId);
        if (!this.dropZone) return;

        this.dropZone.addEventListener('dragover', e => { e.preventDefault(); this.dropZone.classList.add('dragover'); });
        this.dropZone.addEventListener('dragleave', () => this.dropZone.classList.remove('dragover'));
        this.dropZone.addEventListener('drop', e => {
            e.preventDefault();
            this.dropZone.classList.remove('dragover');
            this.addFiles(e.dataTransfer.files);
        });
        const input = this.dropZone.querySelector('input[type=file]');
        if (input) input.addEventListener('change', e => this.addFiles(e.target.files));
    },

    addFiles(fileList) {
        for (const f of fileList) {
            // Check both MIME type AND file extension (MIME varies by browser)
            const allowedMimes = ['application/pdf','application/vnd.openxmlformats-officedocument.wordprocessingml.document','application/octet-stream'];
            const allowedExts = ['.pdf','.docx'];
            const ext = '.' + f.name.split('.').pop().toLowerCase();
            const mimeOk = allowedMimes.includes(f.type);
            const extOk = allowedExts.includes(ext);
            if (!mimeOk && !extOk) {
                showToast(`Unsupported file format: ${f.name}`, 'error'); continue;
            }
            if (f.size > 50 * 1024 * 1024) {
                showToast(`File too large (max 50MB): ${f.name}`, 'error'); continue;
            }
            this.files.push(f);
        }
        this.render();
    },

    removeFile(index) { this.files.splice(index, 1); this.render(); },

    render() {
        if (!this.fileListEl) return;
        if (this.files.length === 0) {
            this.fileListEl.innerHTML = '';
            return;
        }
        this.fileListEl.innerHTML = this.files.map((f, i) => `
            <div class="file-item">
                <span class="file-icon">${f.name.toLowerCase().endsWith('.pdf')?'📄':'📝'}</span>
                <div class="file-info">
                    <span class="file-name">${f.name}</span>
                    <span class="file-size">${(f.size/1024).toFixed(1)} KB</span>
                </div>
                <button class="btn-icon" onclick="Uploader.removeFile(${i})" title="Remove">&times;</button>
            </div>`).join('');
    },

    getFormData(sessionId) {
        const fd = new FormData();
        this.files.forEach(f => fd.append('files', f));
        if (sessionId) fd.append('session_id', sessionId);
        return fd;
    },

    clear() { this.files = []; this.render(); }
};
