"""Reporter: turns events into short Bengali notes for the owner. It only writes them to
the agent's own outbox; sending them to Telegram is switched on when the agent is applied."""
from boss import Worker

T = {"offer.new": "🆕 নতুন অফার: {name} ({state})", "offer.open": "🟢 অফার খুলেছে: {name}",
     "offer.over": "⚪ অফার শেষ: {name}", "plan.ready": "✅ {name} আগে থেকেই তৈরি, খোলার অপেক্ষায়",
     "plan.golive": "🚀 {name} লাইভ করার জন্য প্রস্তুত। খরচ {cost} BNB, রেট ${unit}",
     "plan.engine": "🛠 {name}: নতুন ধরনের কন্ট্রাক্ট, আলাদা কোড লাগবে",
     "plan.known": "ℹ️ {name}: এর আলাদা কোড বটে আগে থেকেই আছে",
     "plan.waiting": "⏳ {name} এখনো তৈরি না: {why}",
     "job.stopped": "⚠️ #{job} থেমেছে: {why}", "job.unclear": "🔴 #{job} হাতে দেখতে হবে: {why}",
     "trouble": "🔴 {worker}: {text}"}


class Reporter(Worker):
    name, hears = "reporter", tuple(T)

    def on_event(self, e):
        d = dict({k: "-" for k in ("name", "state", "why", "cost", "unit", "job", "worker", "text")},
                 **{k: v for k, v in e["data"].items() if v is not None})
        if d["name"] == "-":
            d["name"] = e["offer"].upper()
        text = T[e["kind"]].format(**d)
        self.box.append("outbox.jsonl", {"at": e["at"], "kind": e["kind"], "text": text})
        print(text, flush=True)
