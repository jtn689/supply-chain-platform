import type { Metadata } from "next"
import "./globals.css"
import ClientProviders from "./providers"

export const metadata: Metadata = {
  title: "五金供应链平台",
  description: "打通上下游供应链管理平台",
}

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="zh-CN" className="h-full">
      <body className="h-full bg-gray-50 antialiased">
        <ClientProviders>{children}</ClientProviders>
      </body>
    </html>
  )
}
