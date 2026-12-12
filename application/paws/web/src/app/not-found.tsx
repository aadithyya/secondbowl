import Link from "next/link";
import { Page } from "@/components/Page";
export default function NotFound() { return <Page><h1>We couldn’t find that page</h1><Link className="btn inline" href="/">Back to home</Link></Page>; }
