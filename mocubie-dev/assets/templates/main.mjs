export function main(ctx) {
    ctx.progress({ message: ctx.t("cleaning") });
    let lines = ctx.inputs.text.split(/\r\n?|\n/).map(line => line.trim());
    if (ctx.params.discardBlank) lines = lines.filter(Boolean);
    ctx.summary({ keptLines: lines.length });
    return { result: lines.join("\n") };
}
