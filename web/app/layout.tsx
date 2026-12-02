import './styles.css';
import type { Metadata } from 'next';
export const metadata: Metadata = { title: 'RepoDNA Studio · ARA 429', description: 'Repository intelligence, architecture mapping and technical health.' };
export default function RootLayout({ children }: Readonly<{ children: React.ReactNode }>) { return <html lang="pt-BR"><body>{children}</body></html>; }
