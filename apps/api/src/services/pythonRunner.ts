import { randomUUID } from "node:crypto";
import { spawn } from "node:child_process";
import {
  lstat,
  mkdir,
  readFile,
  readdir,
  realpath,
  rm,
  stat,
} from "node:fs/promises";
import path from "node:path";
import { fileURLToPath } from "node:url";

const IMAGE_EXTENSIONS = new Set([".jpg", ".jpeg", ".png", ".bmp", ".tif", ".tiff"]);
const MAX_INPUT_DEPTH = 8;
const MAX_IMAGES_PER_RUN = 250;
const MAX_IMAGE_BYTES = 25 * 1024 * 1024;
const MAX_TOTAL_IMAGE_BYTES = 256 * 1024 * 1024;
const DEFAULT_TIMEOUT_MS = 180_000;
const MAX_TIMEOUT_MS = 900_000;
const MAX_CAPTURED_OUTPUT = 64 * 1024;

export type QualityStatusCounts = {
  PASS: number;
  REVIEW: number;
  FAIL: number;
};

export type PythonQualitySummary = {
  records: number;
  quality_status_counts: QualityStatusCounts;
  pass_rate: number;
  review_rate: number;
  fail_rate: number;
  raw_images_modified: false;
  scientific_status: "engineering_audit_only";
  note: string;
};

export type PythonQualityRunResult = {
  runId: string;
  status: "completed";
  summary: PythonQualitySummary;
  artifacts: {
    qualityCsv: "quality.csv";
    summaryJson: "summary.json";
  };
};

export type PythonRunnerConfig = {
  pythonExecutable?: string;
  qualityInputDir?: string;
  artifactsDir: string;
  timeoutMs?: number;
  repositoryRoot?: string;
};

export type CommandOptions = {
  cwd: string;
  env: NodeJS.ProcessEnv;
  shell: false;
  timeoutMs: number;
};

export type CommandResult = {
  exitCode: number | null;
  stdout: string;
  stderr: string;
  timedOut: boolean;
};

export type CommandExecutor = (
  executable: string,
  args: string[],
  options: CommandOptions,
) => Promise<CommandResult>;

export class PythonRunnerError extends Error {
  constructor(
    message: string,
    readonly code: "NOT_CONFIGURED" | "INVALID_INPUT" | "TIMEOUT" | "PROCESS_FAILED" | "INVALID_OUTPUT",
  ) {
    super(message);
    this.name = "PythonRunnerError";
  }
}

function isWithin(parent: string, candidate: string): boolean {
  const relative = path.relative(parent, candidate);
  return relative === "" || (!relative.startsWith(`..${path.sep}`) && relative !== ".." && !path.isAbsolute(relative));
}

function repositoryRootFromModule(): string {
  return path.resolve(path.dirname(fileURLToPath(import.meta.url)), "../../../..");
}

function pythonEnvironment(repositoryRoot: string): NodeJS.ProcessEnv {
  const env: NodeJS.ProcessEnv = {
    PATH: process.env.PATH ?? process.env.Path ?? "",
    PYTHONPATH: path.join(repositoryRoot, "src"),
    PYTHONUTF8: "1",
  };

  if (process.platform === "win32") {
    const systemRoot = process.env.SystemRoot ?? process.env.SYSTEMROOT;
    if (systemRoot) env.SystemRoot = systemRoot;
    for (const key of ["WINDIR", "TEMP", "TMP", "USERPROFILE", "PATHEXT"]) {
      const value = process.env[key];
      if (value) env[key] = value;
    }
    env.PATHEXT ??= ".COM;.EXE;.BAT;.CMD";
  } else {
    for (const key of ["HOME", "TMPDIR"]) {
      const value = process.env[key];
      if (value) env[key] = value;
    }
  }

  return env;
}

function appendBounded(current: string, chunk: Buffer): string {
  const next = current + chunk.toString("utf8");
  return next.length <= MAX_CAPTURED_OUTPUT
    ? next
    : next.slice(next.length - MAX_CAPTURED_OUTPUT);
}

const spawnCommand: CommandExecutor = (executable, args, options) =>
  new Promise((resolve, reject) => {
    const child = spawn(executable, args, {
      cwd: options.cwd,
      env: options.env,
      shell: false,
      windowsHide: true,
      stdio: ["ignore", "pipe", "pipe"],
    });

    let stdout = "";
    let stderr = "";
    let timedOut = false;

    child.stdout.on("data", (chunk: Buffer) => {
      stdout = appendBounded(stdout, chunk);
    });
    child.stderr.on("data", (chunk: Buffer) => {
      stderr = appendBounded(stderr, chunk);
    });
    child.once("error", reject);

    const timeout = setTimeout(() => {
      timedOut = true;
      child.kill("SIGTERM");
    }, options.timeoutMs);

    child.once("close", (exitCode) => {
      clearTimeout(timeout);
      resolve({ exitCode, stdout, stderr, timedOut });
    });
  });

async function countImagesWithoutFollowingLinks(inputRoot: string): Promise<number> {
  let count = 0;
  let totalBytes = 0;

  async function visit(directory: string, depth: number): Promise<void> {
    if (depth > MAX_INPUT_DEPTH) {
      throw new PythonRunnerError("The configured image folder is nested too deeply.", "INVALID_INPUT");
    }

    const entries = await readdir(directory, { withFileTypes: true });
    for (const entry of entries) {
      const candidate = path.join(directory, entry.name);
      const info = await lstat(candidate);
      if (info.isSymbolicLink()) {
        throw new PythonRunnerError("Symbolic links are not allowed in the configured image folder.", "INVALID_INPUT");
      }

      if (entry.isDirectory()) {
        await visit(candidate, depth + 1);
        continue;
      }

      if (!entry.isFile() || !IMAGE_EXTENSIONS.has(path.extname(entry.name).toLowerCase())) continue;
      if (info.size > MAX_IMAGE_BYTES) {
        throw new PythonRunnerError("An image exceeds the 25 MB per-file limit.", "INVALID_INPUT");
      }
      totalBytes += info.size;
      if (totalBytes > MAX_TOTAL_IMAGE_BYTES) {
        throw new PythonRunnerError("The image folder exceeds the 256 MB total input limit.", "INVALID_INPUT");
      }
      count += 1;
      if (count > MAX_IMAGES_PER_RUN) {
        throw new PythonRunnerError(
          `The configured folder exceeds the ${MAX_IMAGES_PER_RUN}-image limit for one run.`,
          "INVALID_INPUT",
        );
      }
    }
  }

  await visit(inputRoot, 0);
  return count;
}

function parseSummary(value: unknown): PythonQualitySummary {
  if (!value || typeof value !== "object") {
    throw new PythonRunnerError("Python returned an invalid summary.", "INVALID_OUTPUT");
  }

  const raw = value as Record<string, unknown>;
  const counts = raw.quality_status_counts as Record<string, unknown> | undefined;
  const records = raw.records;
  const pass = counts?.PASS;
  const review = counts?.REVIEW;
  const fail = counts?.FAIL;
  const passRate = raw.pass_rate;
  const reviewRate = raw.review_rate;
  const failRate = raw.fail_rate;
  const numeric = (candidate: unknown): candidate is number =>
    typeof candidate === "number" && Number.isFinite(candidate) && candidate >= 0;
  const rate = (candidate: unknown): candidate is number =>
    numeric(candidate) && candidate <= 1;

  if (
    !numeric(records) ||
    !Number.isInteger(records) ||
    !numeric(pass) ||
    !Number.isInteger(pass) ||
    !numeric(review) ||
    !Number.isInteger(review) ||
    !numeric(fail) ||
    !Number.isInteger(fail) ||
    !rate(passRate) ||
    !rate(reviewRate) ||
    !rate(failRate) ||
    raw.raw_images_modified !== false ||
    raw.scientific_status !== "engineering_audit_only" ||
    typeof raw.note !== "string"
  ) {
    throw new PythonRunnerError("Python summary does not match the expected quality-audit contract.", "INVALID_OUTPUT");
  }

  if (pass + review + fail !== records) {
    throw new PythonRunnerError("Python quality counts do not match the record total.", "INVALID_OUTPUT");
  }

  return {
    records,
    quality_status_counts: { PASS: pass, REVIEW: review, FAIL: fail },
    pass_rate: passRate,
    review_rate: reviewRate,
    fail_rate: failRate,
    raw_images_modified: false,
    scientific_status: "engineering_audit_only",
    note: raw.note,
  };
}

export async function runPythonQualityAudit(
  config: PythonRunnerConfig,
  executor: CommandExecutor = spawnCommand,
): Promise<PythonQualityRunResult> {
  if (!config.qualityInputDir?.trim()) {
    throw new PythonRunnerError("The local quality input folder is not configured.", "NOT_CONFIGURED");
  }

  const timeoutMs = config.timeoutMs ?? DEFAULT_TIMEOUT_MS;
  if (!Number.isInteger(timeoutMs) || timeoutMs < 1_000 || timeoutMs > MAX_TIMEOUT_MS) {
    throw new PythonRunnerError("The Python runner timeout must be between 1 and 15 minutes.", "INVALID_INPUT");
  }

  const repositoryRoot = path.resolve(config.repositoryRoot ?? repositoryRootFromModule());
  const repositoryRootReal = await realpath(repositoryRoot);
  const inputRootReal = await realpath(path.resolve(config.qualityInputDir));
  const inputInfo = await stat(inputRootReal);

  if (!inputInfo.isDirectory()) {
    throw new PythonRunnerError("The configured quality input path is not a directory.", "INVALID_INPUT");
  }

  const imageCount = await countImagesWithoutFollowingLinks(inputRootReal);
  if (imageCount === 0) {
    throw new PythonRunnerError("No supported images were found in the configured input folder.", "INVALID_INPUT");
  }

  const qualityConfigPath = path.join(repositoryRootReal, "configs", "quality_gate", "njn_v1.yaml");
  const qualityConfigReal = await realpath(qualityConfigPath);
  const qualityConfigInfo = await stat(qualityConfigReal);
  if (!qualityConfigInfo.isFile() || !isWithin(repositoryRootReal, qualityConfigReal)) {
    throw new PythonRunnerError("The quality-gate configuration is not a regular repository file.", "INVALID_INPUT");
  }

  const artifactsBase = path.resolve(config.artifactsDir);
  await mkdir(artifactsBase, { recursive: true });
  const artifactsRootReal = await realpath(artifactsBase);
  if (isWithin(inputRootReal, artifactsRootReal) || isWithin(artifactsRootReal, inputRootReal)) {
    throw new PythonRunnerError("The image input folder and artifact output folder must not overlap.", "INVALID_INPUT");
  }
  const runsParent = path.join(artifactsRootReal, "quality-runs");
  await mkdir(runsParent, { recursive: true });
  const runsParentReal = await realpath(runsParent);

  if (!isWithin(artifactsRootReal, runsParentReal)) {
    throw new PythonRunnerError("The quality output folder resolves outside the artifact root.", "INVALID_INPUT");
  }

  const runId = randomUUID();
  const outputDir = path.join(runsParentReal, runId);
  try {
    await lstat(outputDir);
    throw new PythonRunnerError("The generated output folder already exists; refusing to overwrite it.", "INVALID_INPUT");
  } catch (error) {
    if (error instanceof PythonRunnerError) throw error;
    if ((error as NodeJS.ErrnoException).code !== "ENOENT") throw error;
  }

  const pythonExecutable = config.pythonExecutable?.trim() || (process.platform === "win32" ? "python" : "python3");
  const args = [
    "-m", "smartbio.cli", "quality",
    "--images", inputRootReal,
    "--config", qualityConfigReal,
    "--output", outputDir,
  ];

  try {
    const result = await executor(pythonExecutable, args, {
      cwd: repositoryRootReal,
      env: pythonEnvironment(repositoryRootReal),
      shell: false,
      timeoutMs,
    });

    if (result.timedOut) {
      throw new PythonRunnerError("The Python quality audit exceeded its execution time limit.", "TIMEOUT");
    }
    if (result.exitCode !== 0) {
      throw new PythonRunnerError(
        `The Python quality audit failed (exit code ${String(result.exitCode)}).`,
        "PROCESS_FAILED",
      );
    }

    const summaryPath = path.join(outputDir, "summary.json");
    const csvPath = path.join(outputDir, "quality.csv");
    const [summaryText, csvInfo] = await Promise.all([
      readFile(summaryPath, "utf8"),
      stat(csvPath),
    ]);
    if (!csvInfo.isFile()) {
      throw new PythonRunnerError("Python did not create the expected quality CSV.", "INVALID_OUTPUT");
    }

    const summary = parseSummary(JSON.parse(summaryText) as unknown);
    if (summary.records !== imageCount) {
      throw new PythonRunnerError("The Python result count does not match the input image inventory.", "INVALID_OUTPUT");
    }

    return {
      runId,
      status: "completed",
      summary,
      artifacts: {
        qualityCsv: "quality.csv",
        summaryJson: "summary.json",
      },
    };
  } catch (error) {
    await rm(outputDir, { recursive: true, force: true }).catch(() => undefined);
    if (error instanceof PythonRunnerError) throw error;
    throw new PythonRunnerError("The Python quality runner could not complete the command.", "PROCESS_FAILED");
  }
}
