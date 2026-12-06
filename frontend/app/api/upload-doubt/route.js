import { NextResponse } from 'next/server';

export async function POST() {
  return NextResponse.json(
    { message: "This route is no longer used. Use direct API calls from JSX files." },
    { status: 405 }
  );
}
