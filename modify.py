from pathlib import Path
p=Path('/mnt/data/td_work/td-microfinance-business/index.html')
s=p.read_text()
s=s.replace('''      <div class="row-list" id="loans-list"></div>
    </div>
  </section>''','''      <div class="row-list" id="loans-list"></div>
    </div>
    <div class="card-plain" style="margin-top:16px;">
      <div class="panel-head" style="margin-bottom:14px;">
        <div class="section-head" style="margin-bottom:0;"><span class="ic">📦</span> Completed / Archived Loans</div>
        <span class="field-hint">Fully paid loans are stored here with their complete history.</span>
      </div>
      <div class="row-list" id="archived-loans-list"></div>
    </div>
  </section>''',1)
# Add archiving helper before render orchestrator
needle='''  /* ======================================================\n     Render orchestrator\n  ====================================================== */\n  function renderAll(){\n    renderDashboard();'''
repl='''  /* ======================================================\n     Completed loan archive\n  ====================================================== */\n  function syncLoanArchive(){
    // A fully settled loan is moved out of Active Loans without deleting any data.
    // If a payment edit/backtrack reopens a balance, it returns to Active Loans.
    loans.forEach(loan=>{
      const st = computeLoanState(loan);
      if(st.balance <= 0.5 && !loan.archived && !loan.archiveRestored){
        loan.archived = true;
        loan.archivedAt = todayISO();
      } else if(st.balance > 0.5 && loan.archived){
        loan.archived = false;
        loan.archiveRestored = false;
        delete loan.archivedAt;
      }
    });
  }

  /* ======================================================\n     Render orchestrator\n  ====================================================== */
  function renderAll(){
    syncLoanArchive();
    renderDashboard();'''
if needle not in s: raise SystemExit('render orchestrator needle missing')
s=s.replace(needle,repl,1)
# Replace renderLoans initial body logic and add archived renderer before populateSelect
s=s.replace('''    if(!loans.length){
      el.innerHTML = `<div class="empty-state">No loans yet.</div>`;
    } else {
      const sorted = [...loans].sort((a,b)=>a.loanId.localeCompare(b.loanId));''','''    const activeLoans = loans.filter(l=>!l.archived);
    const archivedLoans = loans.filter(l=>l.archived);
    if(!activeLoans.length){
      el.innerHTML = `<div class="empty-state">No active loans. Fully paid loans appear in the archive below.</div>`;
    } else {
      const sorted = [...activeLoans].sort((a,b)=>a.loanId.localeCompare(b.loanId));''',1)
needle='''      });
    }
    populateSelect("pay-loan", loans.map(l=>{'''
repl='''      });
    }
    const archivedEl = document.getElementById("archived-loans-list");
    if(archivedEl){
      archivedEl.innerHTML = archivedLoans.length ? [...archivedLoans].sort((a,b)=>a.loanId.localeCompare(b.loanId)).map(loan=>{
        const b = borrowerById(loan.borrowerId);
        const st = computeLoanState(loan);
        return `<div class="list-row">
          <div>
            <div class="row-title">${esc(loan.loanId)} · ${esc(b ? b.name : "—")}</div>
            <div class="row-sub">${esc(loan.purpose)} · ${peso(loan.principal)} · Completed ${loan.archivedAt ? fmtDate(loan.archivedAt) : ""}</div>
            <div class="row-sub">Paid in full · ${loan.ledger.filter(e=>e.type==="payment").length} payment record(s)</div>
          </div>
          <div style="display:flex; align-items:center; gap:6px;">
            <div style="text-align:right; margin-right:4px;"><div class="row-amount">${peso(st.balance)}</div><span class="tag paid">Fully paid</span></div>
            <button class="fire-btn" title="Restore to Active Loans" data-loan-restore="${esc(loan.loanId)}">↩️</button>
            <button class="fire-btn" title="Print loan agreement" data-loan-agreement="${esc(loan.loanId)}">📝</button>
          </div>
        </div>`;
      }).join("") : `<div class="empty-state">No completed loans yet.</div>`;
      archivedEl.querySelectorAll("[data-loan-restore]").forEach(btn=>btn.addEventListener("click",()=>{
        const loan = loanById(btn.dataset.loanRestore);
        if(!loan) return;
        loan.archived = false;
        loan.archiveRestored = true;
        delete loan.archivedAt;
        toast(`${loan.loanId} restored to Active Loans`);
        renderAll();
      }));
      archivedEl.querySelectorAll("[data-loan-agreement]").forEach(btn=>btn.addEventListener("click",()=>printLoanAgreement(btn.dataset.loanAgreement)));
    }
    populateSelect("pay-loan", loans.filter(l=>!l.archived).map(l=>{'''
if needle not in s: raise SystemExit('renderLoans ending needle missing')
s=s.replace(needle,repl,1)
# Validate optional archive metadata harmlessly; load existing schema untouched. Add archive fields to save payload naturally via loans.
p.write_text(s)
