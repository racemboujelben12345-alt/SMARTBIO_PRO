import assert from "node:assert/strict";
import { mkdtemp, mkdir, readFile, rm, stat, writeFile } from "node:fs/promises";
import os from "node:os";
import path from "node:path";
import test from "node:test";
import {
  runPythonQualityAudit,
  type CommandExecutor,
} from "../src/services/pythonRunner.js";

const SUMMARY = {
  records: 1,
  quality_status_counts: { PASS: 1, REVIEW: 0, FAIL: 0 },
  pass_rate: 1,
  review_rate: 0,
  fail_rate: 0,
  raw_images_modified: false,
  scientific_status: "engineering_audit_only",
  note: "Synthetic software test only; thresholds are not clinical thresholds.",
};

async function makeFixture() {
  const root = await mkdtemp(path.join(os.tmpdir(), "smartbio-python-runner-"));
  const inputDir = path.join(root, "synthetic-input");
  const configDir = path.join(root, "configs", "quality_gate");
  const artifactsDir = path.join(root, "outputs", "local");
  await mkdir(inputDir, { recursive: true });
  await mkdir(configDir, { recursive: true });
  await writeFile(path.join(configDir, "njn_v1.yaml"), "low_sharpness: 0\n");
  // The runner inventories extensions only; the Python CLI test separately decodes a real synthetic BMP.
  await writeFile(path.join(inputDir, "synthetic.bmp"), Buffer.from("synthetic fixture"));
  return { root, inputDir, artifactsDir };
}

function outputArg(args: string[]): string {
  const index = args.indexOf("--output");
  assert.notEqual(index, -1);
  return args[index + 1];
}

test("Python runner invokes the fixed quality CLI with shell disabled and returns aggregate metadata only", async () => {
  const fixture = await makeFixture();
  try {
    let invoked = false;
    const executor: CommandExecutor = async (executable, args, options) => {
      invoked = true;
      assert.equal(executable, "python-test");
      assert.deepEqual(args.slice(0, 4), ["-m", "smartbio.cli", "quality", "--images"]);
      assert.equal(args[args.indexOf("--images") + 1], fixture.inputDir);
      assert.equal(args[args.indexOf("--config") + 1], path.join(fixture.root, "configs", "quality_gate", "njn_v1.yaml"));
      assert.equal(options.cwd, fixture.root);
      assert.equal(options.shell, false);
      assert.equal(options.timeoutMs, 30_000);
      assert.equal(options.env.PYTHONPATH, path.join(fixture.root, "src"));
      assert.equal(options.env.SUPABASE_URL, undefined);
      assert.equal(options.env.SUPABASE_JWT_SECRET, undefined);

      const outputDir = outputArg(args);
      await mkdir(outputDir, { recursive: true });
      await writeFile(path.join(outputDir, "summary.json"), JSON.stringify(SUMMARY));
      await writeFile(path.join(outputDir, "quality.csv"), "quality_status\nPASS\n");
      return { exitCode: 0, stdout: "ok", stderr: "", timedOut: false };
    };

    const result = await runPythonQualityAudit({
      pythonExecutable: "python-test",
      qualityInputDir: fixture.inputDir,
      artifactsDir: fixture.artifactsDir,
      timeoutMs: 30_000,
      repositoryRoot: fixture.root,
    }, executor);

    assert.equal(invoked, true);
    assert.equal(result.status, "completed");
    assert.equal(result.summary.records, 1);
    assert.deepEqual(result.summary.quality_status_counts, { PASS: 1, REVIEW: 0, FAIL: 0 });
    assert.deepEqual(result.artifacts, { qualityCsv: "quality.csv", summaryJson: "summary.json" });
    assert.equal("image_path" in result.summary, false);
  } finally {
    await rm(fixture.root, { recursive: true, force: true });
  }
});

test("Python runner refuses an empty input folder before starting a process", async () => {
  const fixture = await makeFixture();
  try {
    await rm(path.join(fixture.inputDir, "synthetic.bmp"));
    let invoked = false;
    const executor: CommandExecutor = async () => {
      invoked = true;
      return { exitCode: 0, stdout: "", stderr: "", timedOut: false };
    };

    await assert.rejects(
      runPythonQualityAudit({
        qualityInputDir: fixture.inputDir,
        artifactsDir: fixture.artifactsDir,
        repositoryRoot: fixture.root,
      }, executor),
      /No supported images/,
    );
    assert.equal(invoked, false);
  } finally {
    await rm(fixture.root, { recursive: true, force: true });
  }
});

test("Python runner deletes only its unique partial output after a failed process", async () => {
  const fixture = await makeFixture();
  let partialOutput = "";
  try {
    const executor: CommandExecutor = async (_executable, args) => {
      partialOutput = outputArg(args);
      await mkdir(partialOutput, { recursive: true });
      await writeFile(path.join(partialOutput, "partial.txt"), "temporary");
      return { exitCode: 2, stdout: "", stderr: "failure", timedOut: false };
    };

    await assert.rejects(
      runPythonQualityAudit({
        qualityInputDir: fixture.inputDir,
        artifactsDir: fixture.artifactsDir,
        repositoryRoot: fixture.root,
      }, executor),
      /failed \(exit code 2\)/,
    );

    await assert.rejects(stat(partialOutput), { code: "ENOENT" });
    const remaining = await readFile(path.join(fixture.inputDir, "synthetic.bmp"));
    assert.equal(remaining.toString(), "synthetic fixture");
  } finally {
    await rm(fixture.root, { recursive: true, force: true });
  }
});

test("Python runner refuses a client-unconfigured source folder", async () => {
  const fixture = await makeFixture();
  try {
    await assert.rejects(
      runPythonQualityAudit({
        qualityInputDir: undefined,
        artifactsDir: fixture.artifactsDir,
        repositoryRoot: fixture.root,
      }),
      /not configured/,
    );
  } finally {
    await rm(fixture.root, { recursive: true, force: true });
  }
});
