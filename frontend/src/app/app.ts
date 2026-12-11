import { HttpClient } from '@angular/common/http';
import { Component, computed, inject, signal } from '@angular/core';

interface Commitment {
  page: number;
  text: string;
  label: string;
  score: number;
  explanation: string;
}

interface Report {
  company: string;
  filename: string;
  specificity_score: number;
  rating: string;
  tone: string;
  n_commitments: number;
  n_sentences: number;
  n_specific: number;
  pct_specific: number;
  commitments: Commitment[];
}

@Component({
  selector: 'app-root',
  templateUrl: './app.html',
  styleUrl: './app.css',
})
export class App {

  private http = inject(HttpClient);

  allReports = signal<Report[]>([]);
  selectedNumber = signal(0);
  isLoading = signal(true);
  errorMessage = signal('');

  currentReport = computed(() => this.allReports()[this.selectedNumber()]);

  constructor() {

    this.loadReports();
  }

  loadReports() {

    this.isLoading.set(true);

    this.http.get<Report[]>('/api/reports').subscribe({

      next: (reports) => {
        this.allReports.set(reports);
        this.isLoading.set(false);
      },

      error: () => {
        this.errorMessage.set('Could not reach the Flask server.');
        this.isLoading.set(false);
      },
    });
  }

  uploadReports(event: Event) {

    const fileInput = event.target as HTMLInputElement;
    const formData = new FormData();

    for (const file of Array.from(fileInput.files || [])) {
      formData.append('pdf', file);
    }

    this.isLoading.set(true);

    this.http.post('/api/upload', formData).subscribe({

      next: () => {
        fileInput.value = '';
        this.selectedNumber.set(0);
        this.loadReports();
      },

      error: () => {
        this.errorMessage.set('Upload failed.');
        this.isLoading.set(false);
      },
    });
  }
}
