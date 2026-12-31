def main(ctx):
    ctx.progress({"message": ctx.t("cleaning")})
    source = ctx.inputs["text"].replace("\r\n", "\n").replace("\r", "\n")
    lines = [line.strip() for line in source.split("\n")]
    if ctx.params["discardBlank"]:
        lines = [line for line in lines if line]
    ctx.summary({"keptLines": len(lines)})
    return {"result": "\n".join(lines)}
