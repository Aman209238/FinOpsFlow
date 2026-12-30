export const TOTALS = {
  total: 91657.29,
  aws: 46868.12,
  azure: 44789.17,
  awsShare: 51.12,
  azureShare: 48.88,
  records: 394,
  batches: 2,
  avgDaily: 91657.29 / 183,
  momChange: 6.4,
  anomalies: 6,
};

export const monthly = [
  { month: 'Aug', aws: 6540, azure: 6300 },
  { month: 'Sep', aws: 7280, azure: 6930 },
  { month: 'Oct', aws: 8030, azure: 7660 },
  { month: 'Nov', aws: 7610, azure: 7310 },
  { month: 'Dec', aws: 8710, azure: 8270 },
  { month: 'Jan', aws: 8698.12, azure: 8319.17 },
].map(d => ({ ...d, total: d.aws + d.azure }));

export const daily = Array.from({ length: 30 }, (_, i) => {
  const day = i + 1;
  const base = 980 + Math.sin(i * 0.7) * 180 + (i % 7 === 5 ? 340 : 0) + i * 6;
  return { day: `Jan ${day}`, aws: Math.round(base * 0.51), azure: Math.round(base * 0.49) };
});

export interface ServiceCost { service: string; provider: 'AWS' | 'Azure' | 'Both'; cost: number; share: number; trend: number; }
export const services: ServiceCost[] = [
  { service: 'EC2 Compute', provider: 'AWS', cost: 28420.15, share: 31.0, trend: 4.2 },
  { service: 'Azure Virtual Machines', provider: 'Azure', cost: 19340.80, share: 21.1, trend: 2.8 },
  { service: 'S3 & Blob Storage', provider: 'Both', cost: 11840.22, share: 12.9, trend: -1.4 },
  { service: 'Azure SQL Database', provider: 'Azure', cost: 8640.10, share: 9.4, trend: 7.1 },
  { service: 'EKS / AKS Kubernetes', provider: 'Both', cost: 7420.55, share: 8.1, trend: 11.3 },
  { service: 'Lambda & Azure Functions', provider: 'Both', cost: 5980.38, share: 6.5, trend: -3.2 },
  { service: 'Networking & CDN', provider: 'Both', cost: 5210.09, share: 5.7, trend: 1.9 },
  { service: 'Other Services', provider: 'Both', cost: 4805.0, share: 5.3, trend: 0.6 },
];

export type Severity = 'Low' | 'Medium' | 'High' | 'Critical';
export interface Anomaly {
  id: string; date: string; provider: string; service: string; resource: string;
  actual: number; expected: number; deviation: number; severity: Severity; status: string;
}
export const anomalies: Anomaly[] = [
  { id: 'ANM-1042', date: '2026-01-18', provider: 'AWS', service: 'EC2 Compute', resource: 'i-0a4f…prod-api-03', actual: 1842.5, expected: 920.0, deviation: 100.3, severity: 'Critical', status: 'Investigating' },
  { id: 'ANM-1041', date: '2026-01-15', provider: 'Azure', service: 'Azure SQL Database', resource: 'sql-prod-eu-01', actual: 1260.0, expected: 780.0, deviation: 61.5, severity: 'High', status: 'Open' },
  { id: 'ANM-1038', date: '2026-01-11', provider: 'AWS', service: 'EKS Kubernetes', resource: 'eks-node-group-a', actual: 940.75, expected: 640.0, deviation: 47.0, severity: 'High', status: 'Open' },
  { id: 'ANM-1035', date: '2026-01-08', provider: 'Azure', service: 'Azure VMs', resource: 'vm-batch-worker-07', actual: 612.4, expected: 455.0, deviation: 34.6, severity: 'Medium', status: 'Acknowledged' },
  { id: 'ANM-1031', date: '2026-01-03', provider: 'AWS', service: 'S3 Storage', resource: 'prod-backups-bucket', actual: 386.2, expected: 310.0, deviation: 24.6, severity: 'Medium', status: 'Acknowledged' },
  { id: 'ANM-1027', date: '2025-12-29', provider: 'Azure', service: 'Blob Storage', resource: 'archive-blob-eu', actual: 198.9, expected: 165.0, deviation: 20.5, severity: 'Low', status: 'Resolved' },
];

export interface BillingFile { name: string; provider: string; size: string; records: number; uploaded: string; status: string; focus: string; }
export const billingFiles: BillingFile[] = [
  { name: 'aws_billing_2025-12.csv', provider: 'AWS', size: '2.4 MB', records: 212, uploaded: '2026-01-02 09:14', status: 'Processed', focus: 'Normalized ✓' },
  { name: 'azure_usage_2025-12.csv', provider: 'Azure', size: '1.9 MB', records: 182, uploaded: '2026-01-02 09:31', status: 'Processed', focus: 'Normalized ✓' },
];

export const unitEconomics = [
  { metric: 'Cost per API call', value: '$0.0042', trend: -2.1, source: 'Calculated', note: 'From Lambda / API Gateway line items' },
  { metric: 'Cost per active user', value: '$3.84', trend: 1.2, source: 'Calculated', note: 'Requires user count — demo estimate' },
  { metric: 'Compute cost / service', value: '$1,420', trend: 4.2, source: 'Calculated', note: 'EC2 + VMs attributed by tag' },
  { metric: 'Cost per GB stored', value: '$0.021', trend: -0.8, source: 'Calculated', note: 'S3 + Blob storage line items' },
  { metric: 'Cost per transaction', value: '—', trend: 0, source: 'Needs business data', note: 'Connect transaction counts to calculate' },
  { metric: 'CAC — cloud allocated', value: '—', trend: 0, source: 'Needs business data', note: 'Connect marketing / signup data' },
];

export const fmt = (n: number) => n.toLocaleString('en-US', { style: 'currency', currency: 'USD', maximumFractionDigits: n < 10 ? 4 : 2 });
