<template>
  <div class="d-flex min-vh-100 font-sans" :class="isDarkMode ? 'bg-dark' : 'bg-light'" :style="isDarkMode ? 'background-color: #0f172a;' : ''">
    <!-- Sidebar -->
    <div class="sidebar d-flex flex-column shadow-sm" style="width: 280px; position: fixed; height: 100vh; overflow-y: auto; z-index: 1000; background-color: #1e293b;">
      <!-- Logo/Header -->
      <div class="p-4 mb-2">
        <div class="d-flex align-items-center gap-3 mb-4">
          <div>
            <img :src="require('@/assets/brand/logo-dark.png')" alt="GIRO Bank" class="gb-sidebar-logo" />
            <small class="text-white-50 gb-sidebar-sub">Banking made simple</small>
          </div>
        </div>
        
        <div 
          class="user-profile p-3 rounded-3 d-flex align-items-center gap-3 cursor-pointer hover-bg-light-transition" 
          style="background-color: rgba(255,255,255,0.05);"
          @click="$router.push('/profile')"
        >
          <div class="avatar bg-primary text-white rounded-circle d-flex align-items-center justify-content-center fw-bold position-relative overflow-hidden">
            {{ getInitials(customerName) }}
            <AvatarImg />
          </div>
          <div class="overflow-hidden">
            <h6 class="text-white mb-0 text-truncate">{{ customerName }}</h6>
          </div>
        </div>
      </div>

      <!-- Navigation -->
      <div class="flex-grow-1 px-3">
        <p class="text-uppercase text-white-50 fw-bold ms-2 mb-2" style="font-size: 0.75rem; letter-spacing: 1px;">Menu</p>
        <div class="d-grid gap-1">
          <button
            v-for="item in navItems"
            :key="item.id"
            @click="navigate(item.path)"
            :class="[
              'btn text-start d-flex align-items-center gap-3 px-3 py-2 rounded-3 transition-all',
              currentView === item.id
                ? 'bg-primary text-white shadow-sm'
                : 'btn-ghost-dark text-white-50 hover-text-white'
            ]"
          >
            <component :is="item.icon" :size="20" />
            <span class="fw-medium">{{ item.label }}</span>
          </button>
        </div>
      </div>

      <!-- Dark Mode Toggle -->
      <div class="px-3 py-2 border-top border-secondary border-opacity-25">
        <button 
          class="btn btn-ghost-dark text-white-50 w-100 d-flex align-items-center justify-content-between px-3 py-2 rounded-3 transition-all hover-text-white"
          @click="toggleDarkMode"
        >
          <div class="d-flex align-items-center gap-3">
            <component :is="isDarkMode ? Sun : Moon" :size="20" />
            <span class="fw-medium">{{ isDarkMode ? 'Light Mode' : 'Dark Mode' }}</span>
          </div>
        </button>
      </div>

      <!-- Logout -->
      <!-- <div class="p-3 border-top border-secondary border-opacity-25">
        <button class="btn btn-ghost-dark text-danger-emphasis w-100 d-flex align-items-center justify-content-center gap-2 py-2 hover-bg-danger-subtle" @click="handleLogout">
          <LogOut :size="18" />
          <span class="fw-medium">Sign Out</span>
        </button>
      </div> -->
      <div class="p-3 border-top border-secondary border-opacity-25">
        <button 
          class="logout-btn w-100 d-flex align-items-center justify-content-center gap-2 py-2"
          @click="handleLogout"
        >
          <LogOut :size="18" />
          <span class="fw-semibold">Sign Out</span>
        </button>
      </div>
    </div>

    <!-- Main Content -->
    <div class="flex-grow-1 overflow-auto" style="margin-left: 280px;">
      <!-- Top Header -->
      <header 
        class="border-bottom px-4 py-3 d-flex justify-content-between align-items-center sticky-top shadow-sm"
        :class="isDarkMode ? 'bg-dark' : 'bg-white border-light'"
        :style="isDarkMode ? 'background-color: #1e293b; border-color: rgba(255,255,255,0.1) !important;' : ''"
      >
        <div>
          <h4 :class="isDarkMode ? 'fw-bold text-white mb-0' : 'fw-bold text-dark mb-0'">{{ currentViewTitle }}</h4>
          <p :class="isDarkMode ? 'text-white-50 mb-0 small' : 'text-muted mb-0 small'">{{ currentViewSubtitle }}</p>
        </div>
        <div class="d-flex align-items-center gap-3">
          <button class="btn btn-light rounded-circle p-2 position-relative" @click="toggleNotifications">
            <Bell :size="20" class="text-secondary" />
            <span v-if="unreadCount > 0" class="position-absolute top-0 start-100 translate-middle badge rounded-pill bg-danger">
              {{ unreadCount }}
            </span>
          </button>
        </div>
      </header>

      <!-- Notification Dropdown -->
      <div 
        v-if="showNotifications" 
        class="notification-dropdown position-absolute end-0 me-4 mt-2 rounded-3 shadow-lg" 
        :class="isDarkMode ? 'bg-dark' : 'bg-white'"
        :style="isDarkMode ? 'background-color: #1e293b; border: 1px solid rgba(255,255,255,0.1); width: 320px; max-height: 400px; overflow-y: auto; z-index: 1001;' : 'width: 320px; max-height: 400px; overflow-y: auto; z-index: 1001;'"
      >
        <div class="p-3 border-bottom" :style="isDarkMode ? 'border-color: rgba(255,255,255,0.1);' : ''">
          <h6 :class="isDarkMode ? 'fw-bold mb-0 text-white' : 'fw-bold mb-0'">Notifications</h6>
        </div>
        <div v-if="notifications.length === 0" class="p-4 text-center" :class="isDarkMode ? 'text-white-50' : 'text-muted'">
          No new notifications
        </div>
        <div v-else>
          <div
            v-for="notif in notifications"
            :key="notif.id"
            class="p-3 border-bottom cursor-pointer"
            :class="isDarkMode ? 'border-secondary' : 'hover-bg-light'"
            :style="isDarkMode ? 'border-color: rgba(255,255,255,0.1);' : ''"
            @click="markAsRead(notif.id)"
          >
            <div class="d-flex justify-content-between align-items-start">
              <div class="flex-grow-1">
                <p class="mb-1 fw-semibold" :class="{ 'text-primary': !notif.is_read, 'text-white': isDarkMode && notif.is_read }">{{ notif.title }}</p>
                <p class="mb-0 small" :class="isDarkMode ? 'text-white-50' : 'text-muted'">{{ notif.message }}</p>
              </div>
              <button class="btn btn-sm btn-link text-danger p-0" @click.stop="deleteNotification(notif.id)">
                <X :size="16" />
              </button>
            </div>
          </div>
        </div>
      </div>

      <div class="p-4 p-lg-5 dash-content" :style="isDarkMode ? 'background-color: #0f172a;' : ''">
        <!-- Greeting, UPI ID, Scan & Pay and My QR -->
        <DashboardHero v-if="currentView === 'dashboard'" ref="upiHero" @paid="onUpiPaid" />
        <AddMoneyModal ref="addMoney" />

        <!-- Requests from the bank (remarks sent by the manager) -->
        <BankRequests v-if="currentView === 'dashboard'" />

        <!-- Dashboard View -->
        <div v-if="currentView === 'dashboard'" class="row g-4 dash-grid">
          <!-- Left Column -->
          <div class="col-lg-8">
            <!-- Balance Card -->
            <div class="card border-0 shadow-lg bg-primary bg-gradient text-white mb-4 overflow-hidden position-relative credit-card">
              <div class="card-body p-4 position-relative z-1">
                <div class="d-flex justify-content-between align-items-start mb-4">
                  <div>
                    <p class="mb-1 opacity-75 fw-medium">Total Balance</p>
                    <h1 class="display-5 fw-bold mb-0">₹{{ balance.toLocaleString() }}</h1>
                  </div>
                  <div class="glass-icon p-2 rounded-3">
                    <CreditCard :size="32" class="text-white" />
                  </div>
                </div>
                <div class="d-flex justify-content-between align-items-end">
                  <div>
                    <p class="mb-1 opacity-75 small">Account Number</p>
                    <p 
                      class="mb-0 font-monospace fs-5 cursor-pointer" 
                      @mouseenter="revealAccountNumber"
                      @mouseleave="hideAccountNumber"
                      :title="showAccountNumber ? '' : 'Hover to reveal account number'"
                      style="transition: all 0.3s ease; user-select: none;"
                    >
                      {{ maskedAccountNumber }}
                    </p>
                  </div>
                  <div class="text-end">
                    <p class="mb-0 opacity-75 small">Valid Thru</p>
                    <p class="mb-0 fw-medium">12/28</p>
                  </div>
                </div>
              </div>
              <!-- Decorative Circles -->
              <div class="position-absolute top-0 end-0 translate-middle-y me-n5 mt-n5 rounded-circle bg-white opacity-10" style="width: 300px; height: 300px;"></div>
              <div class="position-absolute bottom-0 start-0 translate-middle-x ms-n5 mb-n5 rounded-circle bg-black opacity-10" style="width: 200px; height: 200px;"></div>
            </div>

            <!-- Quick Actions -->
            <h5 :class="isDarkMode ? 'fw-bold text-white mb-3' : 'fw-bold text-dark mb-3'">Quick Actions</h5>
            <div class="row g-3 mb-4">
              <div class="col-6 col-md-4 col-xxl-2">
                <button 
                  @click="$refs.upiHero && $refs.upiHero.openScan()" 
                  class="btn w-100 h-100 p-3 rounded-4 shadow-sm border-0 d-flex flex-column align-items-center justify-content-center gap-2 hover-lift transition-all qa-scan"
                  :class="isDarkMode ? 'bg-dark' : 'btn-white'"
                  :style="isDarkMode ? 'background-color: #1e293b; border: 1px solid rgba(255,255,255,0.1) !important;' : ''"
                >
                  <div class="icon-box qa-scan-ico rounded-circle p-3 mb-1">
                    <ScanLine :size="24" />
                  </div>
                  <span :class="isDarkMode ? 'fw-medium text-white small' : 'fw-medium text-dark small'">Scan &amp; Pay</span>
                </button>
              </div>
              <div class="col-6 col-md-4 col-xxl-2">
                <button 
                  @click="$refs.addMoney && $refs.addMoney.show()" 
                  class="btn w-100 h-100 p-3 rounded-4 shadow-sm border-0 d-flex flex-column align-items-center justify-content-center gap-2 hover-lift transition-all "
                  :class="isDarkMode ? 'bg-dark' : 'btn-white'"
                  :style="isDarkMode ? 'background-color: #1e293b; border: 1px solid rgba(255,255,255,0.1) !important;' : ''"
                >
                  <div class="icon-box qa-add-ico rounded-circle p-3 mb-1">
                    <PlusCircle :size="24" />
                  </div>
                  <span :class="isDarkMode ? 'fw-medium text-white small' : 'fw-medium text-dark small'">Add Money</span>
                </button>
              </div>
              <div class="col-6 col-md-4 col-xxl-2">
                <button 
                  @click="navigate('/transfer')" 
                  class="btn w-100 h-100 p-3 rounded-4 shadow-sm border-0 d-flex flex-column align-items-center justify-content-center gap-2 hover-lift transition-all"
                  :class="isDarkMode ? 'bg-dark' : 'btn-white'"
                  :style="isDarkMode ? 'background-color: #1e293b; border: 1px solid rgba(255,255,255,0.1) !important;' : ''"
                >
                  <div class="icon-box bg-primary-subtle text-primary rounded-circle p-3 mb-1">
                    <Send :size="24" />
                  </div>
                  <span :class="isDarkMode ? 'fw-medium text-white small' : 'fw-medium text-dark small'">Transfer</span>
                </button>
              </div>
              <div class="col-6 col-md-4 col-xxl-2">
                <button 
                  @click="navigate('/beneficiary')" 
                  class="btn w-100 h-100 p-3 rounded-4 shadow-sm border-0 d-flex flex-column align-items-center justify-content-center gap-2 hover-lift transition-all"
                  :class="isDarkMode ? 'bg-dark' : 'btn-white'"
                  :style="isDarkMode ? 'background-color: #1e293b; border: 1px solid rgba(255,255,255,0.1) !important;' : ''"
                >
                  <div class="icon-box bg-success-subtle text-success rounded-circle p-3 mb-1">
                    <Users :size="24" />
                  </div>
                  <span :class="isDarkMode ? 'fw-medium text-white small' : 'fw-medium text-dark small'">Beneficiaries</span>
                </button>
              </div>
              <div class="col-6 col-md-4 col-xxl-2">
                <button 
                  @click="navigate('/history')" 
                  class="btn w-100 h-100 p-3 rounded-4 shadow-sm border-0 d-flex flex-column align-items-center justify-content-center gap-2 hover-lift transition-all"
                  :class="isDarkMode ? 'bg-dark' : 'btn-white'"
                  :style="isDarkMode ? 'background-color: #1e293b; border: 1px solid rgba(255,255,255,0.1) !important;' : ''"
                >
                  <div class="icon-box bg-warning-subtle text-warning rounded-circle p-3 mb-1">
                    <FileText :size="24" />
                  </div>
                  <span :class="isDarkMode ? 'fw-medium text-white small' : 'fw-medium text-dark small'">History</span>
                </button>
              </div>
              <div class="col-6 col-md-4 col-xxl-2">
                <button 
                  @click="navigate('/payments')" 
                  class="btn w-100 h-100 p-3 rounded-4 shadow-sm border-0 d-flex flex-column align-items-center justify-content-center gap-2 hover-lift transition-all"
                  :class="isDarkMode ? 'bg-dark' : 'btn-white'"
                  :style="isDarkMode ? 'background-color: #1e293b; border: 1px solid rgba(255,255,255,0.1) !important;' : ''"
                >
                  <div class="icon-box bg-info-subtle text-info rounded-circle p-3 mb-1">
                    <MessageSquare :size="24" />
                  </div>
                  <span :class="isDarkMode ? 'fw-medium text-white small' : 'fw-medium text-dark small'">Payments</span>
                </button>
              </div>
            </div>

            <!-- Recent Transactions -->
            <div class="card border-0 shadow-sm rounded-4 overflow-hidden" :class="isDarkMode ? 'bg-dark' : ''" :style="isDarkMode ? 'background-color: #1e293b; border: 1px solid rgba(255,255,255,0.1) !important;' : ''">
              <div class="card-header border-bottom p-4 d-flex justify-content-between align-items-center" :class="isDarkMode ? 'bg-dark' : 'bg-white border-light'" :style="isDarkMode ? 'background-color: #1e293b; border-color: rgba(255,255,255,0.1) !important;' : ''">
                <h5 :class="isDarkMode ? 'fw-bold text-white mb-0' : 'fw-bold text-dark mb-0'">Recent Transactions</h5>
                <button 
                  class="btn btn-link text-decoration-none fw-medium p-0" 
                  :class="isDarkMode ? 'text-white-50' : 'text-primary'"
                  @click="navigate('/history')"
                >
                  View All
                </button>
              </div>
              <div class="card-body p-0" :style="isDarkMode ? 'background-color: #1e293b;' : ''">
                <div v-if="transactions.length === 0" class="p-4 text-center" :class="isDarkMode ? 'text-white-50' : 'text-muted'">
                  No transactions yet
                </div>
                <div v-else class="list-group list-group-flush">
                  <div
                    v-for="transaction in transactions.slice(0, 5)"
                    :key="transaction.id"
                    class="list-group-item p-3 d-flex align-items-center justify-content-between transition-all"
                    :class="isDarkMode ? 'border-secondary' : 'border-light hover-bg-light'"
                    :style="isDarkMode ? 'background-color: #1e293b; border-color: rgba(255,255,255,0.1) !important;' : ''"
                  >
                    <div class="d-flex align-items-center gap-3">
                      <div 
                        :class="[
                          'rounded-circle p-2 d-flex align-items-center justify-content-center',
                          transaction.type === 'credit' 
                            ? 'bg-success-subtle text-success' 
                            : (isDarkMode ? 'bg-dark text-white-50' : 'bg-light text-secondary')
                        ]" 
                        :style="transaction.type === 'debit' && isDarkMode ? 'background-color: rgba(255,255,255,0.1);' : ''"
                        style="width: 40px; height: 40px;"
                      >
                        <ArrowDownLeft v-if="transaction.type === 'credit'" :size="20" />
                        <ArrowUpRight v-else :size="20" />
                      </div>
                      <!-- <div>
                        <p class="mb-0 fw-semibold text-dark">{{ transaction.description }}</p>
                        <small class="text-muted">{{ formatDate(transaction.timestamp) }}</small>
                      </div>  -->
                      <div>
                        <p :class="isDarkMode ? 'mb-0 fw-semibold text-white' : 'mb-0 fw-semibold text-dark'">{{ transaction.description }}</p>
                        <small :class="isDarkMode ? 'text-white-50 me-2' : 'text-muted me-2'">{{ formatDateCard(transaction.timestamp) }}</small>
                        <small :class="isDarkMode ? 'text-white-50' : 'text-muted'">{{ formatTimeCard(transaction.timestamp) }}</small>
                      </div> 

                    </div>
                    <span class="text-nowrap ms-2" :class="['fw-bold', transaction.type === 'debit' ? (isDarkMode ? 'text-white' : 'text-dark') : 'text-success']">
                      {{ transaction.type === 'debit' ? '-' : '+' }}{{ inr(transaction.amount) }}
                    </span>
                  </div>
                </div>
              </div>
            </div>
          </div>

          <!-- Right Column -->
          <div class="col-lg-4">
            <div class="dash-side">
            <!-- Spending Summary (from your real debit transactions) -->
            <div class="card border-0 shadow-sm rounded-4 sp-card" :class="isDarkMode ? 'bg-dark' : ''" :style="isDarkMode ? 'background-color: #1e293b; border: 1px solid rgba(255,255,255,0.1) !important;' : ''">
              <div class="card-body p-4">
                <div class="d-flex justify-content-between align-items-start gap-2 mb-3">
                  <div>
                    <h5 :class="isDarkMode ? 'fw-bold text-white mb-0' : 'fw-bold text-dark mb-0'">Spending Summary</h5>
                    <small :class="isDarkMode ? 'text-white-50' : 'text-muted'">{{ spendingLabel }} · {{ spendingCount }} payment{{ spendingCount === 1 ? '' : 's' }}</small>
                  </div>
                  <div class="sp-toggle" role="tablist">
                    <button v-for="o in spendingPeriods" :key="o.key" type="button" :class="{ on: spendingPeriod === o.key }" @click="setSpendingPeriod(o.key)">{{ o.label }}</button>
                  </div>
                </div>

                <div v-if="spendingLoading" class="sp-empty">Loading...</div>
                <div v-else-if="!spendingCategories.length" class="sp-empty">
                  <Wallet :size="26" />
                  <p class="mb-0">No spending {{ spendingPeriod === 'month' ? 'this month' : 'yet' }}.</p>
                </div>
                <template v-else>
                  <div class="sp-chart-row">
                    <div class="position-relative flex-shrink-0">
                      <div class="pie-chart rounded-circle" :style="pieChartStyle"></div>
                      <div class="sp-hole" :class="isDarkMode ? 'bg-dark' : 'bg-white'" :style="isDarkMode ? 'background-color: #1e293b;' : ''">
                        <span :class="isDarkMode ? 'text-white-50 small' : 'text-muted small'">Spent</span>
                        <span :class="isDarkMode ? 'fw-bold text-white sp-total' : 'fw-bold sp-total'">{{ inr(totalSpending) }}</span>
                      </div>
                    </div>
                    <div class="sp-top" v-if="spendingCategories[0]">
                      <small :class="isDarkMode ? 'text-white-50' : 'text-muted'">Most spent on</small>
                      <b :class="isDarkMode ? 'text-white' : 'text-dark'">{{ spendingCategories[0].name }}</b>
                      <span class="sp-top-amt" :style="{ color: spendingCategories[0].color }">{{ inr(spendingCategories[0].spent_amount) }}</span>
                    </div>
                  </div>

                  <div class="sp-list">
                    <div v-for="category in spendingCategories" :key="category.name" class="sp-row">
                      <div class="d-flex justify-content-between align-items-center mb-1">
                        <span class="d-flex align-items-center gap-2" :class="isDarkMode ? 'text-white fw-medium' : 'text-dark fw-medium'">
                          <i class="sp-dot" :style="{ backgroundColor: category.color }"></i>{{ category.name }}
                          <small :class="isDarkMode ? 'text-white-50' : 'text-muted'">({{ category.count }})</small>
                        </span>
                        <span :class="isDarkMode ? 'text-white' : 'text-dark'"><b>{{ inr(category.spent_amount) }}</b> <small class="text-muted ms-1">{{ category.percentage }}%</small></span>
                      </div>
                      <div class="sp-bar"><span :style="{ width: Math.max(category.percentage, 2) + '%', backgroundColor: category.color }"></span></div>
                    </div>
                  </div>
                </template>
              </div>
            </div>

            <!-- Receive money: your UPI ID -->
            <div v-if="myUpi" class="card border-0 shadow-sm rounded-4 rc-card mt-4">
              <div class="card-body p-4 d-flex align-items-center gap-3">
                <div class="rc-ico"><ScanLine :size="22" /></div>
                <div class="flex-grow-1 min-w-0">
                  <small class="rc-kicker">Receive money</small>
                  <div class="rc-upi text-truncate">{{ myUpi }}</div>
                  <small class="rc-sub">Share your UPI ID or QR with any GIRO Bank customer</small>
                </div>
                <button type="button" class="btn rc-btn" @click="$refs.upiHero && $refs.upiHero.openQr()">My QR</button>
              </div>
            </div>
            </div>
          </div>
        </div>

        <!-- Transfer View -->
        <div v-if="currentView === 'transfer'" class="row g-4">
          <div class="col-lg-6 mx-auto">
            <div class="card border-0 shadow-sm rounded-4" :class="isDarkMode ? 'bg-dark' : ''" :style="isDarkMode ? 'background-color: #1e293b; border: 1px solid rgba(255,255,255,0.1) !important;' : ''">
              <div class="card-body p-4" :style="isDarkMode ? 'background-color: #1e293b;' : ''">
                <h5 :class="isDarkMode ? 'fw-bold text-white mb-4' : 'fw-bold mb-4'">Transfer Funds</h5>
                <div class="mb-3">
                  <label :class="isDarkMode ? 'form-label fw-medium text-white' : 'form-label fw-medium'">Select Beneficiary</label>
                    <!-- <select v-model="transfer.beneficiary_account" class="form-select">
                      <option value="">Choose a beneficiary</option>
                      <option v-for="acc in activeBeneficiaryAccounts" :key="acc" :value="acc">{{ acc }}</option>
                    </select> -->
                    <select 
                      v-model="transfer.beneficiary_account" 
                      class="form-select"
                      :class="isDarkMode ? 'bg-dark text-white' : ''"
                      :style="isDarkMode ? 'background-color: #0f172a; color: white;' : ''"
                    >
                      <option value="">Choose a beneficiary</option>
                      <option v-for="acc in activeBeneficiaryAccounts" :key="acc.account_number" :value="acc.account_number">
                        {{ acc.name }} - {{ acc.account_number }}
                      </option>
                    </select>
                </div>
                <div class="mb-3">
                  <label :class="isDarkMode ? 'form-label fw-medium text-white' : 'form-label fw-medium'">Amount</label>
                  <input 
                    v-model="transfer.amount" 
                    type="number" 
                    class="form-control" 
                    :class="isDarkMode ? 'bg-dark text-white' : ''"
                    :style="isDarkMode ? 'background-color: #0f172a; color: white;' : ''"
                    placeholder="Enter amount"
                  >
                </div>
                <div class="mb-3">
                  <label :class="isDarkMode ? 'form-label fw-medium text-white' : 'form-label fw-medium'">Remarks (optional)</label>
                  <input 
                    v-model="transfer.remarks" 
                    type="text" 
                    class="form-control" 
                    :class="isDarkMode ? 'bg-dark text-white' : ''"
                    :style="isDarkMode ? 'background-color: #0f172a; color: white;' : ''"
                    placeholder="Add a note"
                  >
                </div>
                <button @click="transferFunds" class="btn btn-primary w-100 py-2">
                  <Send :size="18" class="me-2" />
                  Transfer Now
                </button>
              </div>
            </div>
          </div>
        </div>



        <!-- History View -->
        <div v-if="currentView === 'history'" class="th-wrap">
          <div class="th-head">
            <div>
              <h4 class="th-title">Account activity</h4>
              <p class="th-sub">Every rupee in and out of your account, with a statement you can download.</p>
            </div>
            <div class="th-actions">
              <button class="th-btn th-btn-ghost" :disabled="isDownloadingCSV" @click="performCSVDownload(historyPeriod)">
                <Loader2 v-if="isDownloadingCSV" :size="16" class="spinner" />
                <FileSpreadsheet v-else :size="16" /> CSV
              </button>
              <button class="th-btn th-btn-primary" :disabled="isDownloadingPDF" @click="downloadStatementPDF">
                <Loader2 v-if="isDownloadingPDF" :size="16" class="spinner" />
                <Download v-else :size="16" /> {{ isDownloadingPDF ? 'Preparing…' : 'Download PDF statement' }}
              </button>
            </div>
          </div>

          <div v-if="downloadSuccessMessage" class="th-toast">
            <CheckCircle :size="18" /> <span>{{ downloadSuccessMessage }}</span>
            <button type="button" @click="downloadSuccessMessage = null"><X :size="14" /></button>
          </div>

          <div class="th-stats">
            <div class="th-stat in">
              <span class="th-stat-ico"><ArrowDownLeft :size="18" /></span>
              <div><small>Money in</small><b>₹{{ fmtMoney(historyStats.in) }}</b></div>
            </div>
            <div class="th-stat out">
              <span class="th-stat-ico"><ArrowUpRight :size="18" /></span>
              <div><small>Money out</small><b>₹{{ fmtMoney(historyStats.out) }}</b></div>
            </div>
            <div class="th-stat net">
              <span class="th-stat-ico"><Wallet :size="18" /></span>
              <div><small>Net flow</small><b :class="historyStats.in - historyStats.out >= 0 ? 'pos' : 'neg'">{{ historyStats.in - historyStats.out >= 0 ? '+' : '-' }}₹{{ fmtMoney(Math.abs(historyStats.in - historyStats.out)) }}</b></div>
            </div>
            <div class="th-stat count">
              <span class="th-stat-ico"><FileText :size="18" /></span>
              <div><small>Transactions</small><b>{{ filteredHistory.length }}</b></div>
            </div>
          </div>

          <div class="th-panel">
            <div class="th-toolbar">
              <div class="th-seg">
                <button v-for="p in historyPeriods" :key="p.value" type="button" :class="{ on: historyPeriod === p.value }" @click="historyPeriod = p.value">{{ p.label }}</button>
              </div>
              <div class="th-seg small">
                <button v-for="k in [['all','All'],['credit','Money in'],['debit','Money out']]" :key="k[0]" type="button" :class="{ on: historyType === k[0] }" @click="historyType = k[0]">{{ k[1] }}</button>
              </div>
              <div class="th-search">
                <Search :size="15" />
                <input v-model="historySearch" type="text" placeholder="Search transactions" />
              </div>
            </div>

            <div v-if="filteredHistory.length === 0" class="th-empty">
              <div class="th-empty-ico"><FileText :size="28" /></div>
              <h6>No transactions found</h6>
              <p>{{ transactions.length ? 'Try a different period, type or search.' : 'Your transactions will show up here.' }}</p>
            </div>

            <div v-else>
              <div v-for="group in groupedHistory" :key="group.label" class="th-group">
                <div class="th-day">
                  <span>{{ group.label }}</span>
                  <span class="th-day-sum">
                    <template v-if="group.in">+₹{{ fmtMoney(group.in) }}</template>
                    <template v-if="group.in && group.out"> &middot; </template>
                    <template v-if="group.out">-₹{{ fmtMoney(group.out) }}</template>
                  </span>
                </div>
                <div v-for="t in group.items" :key="t.id" class="th-row">
                  <span :class="['th-ico', t.type === 'credit' ? 'in' : 'out']">
                    <ArrowDownLeft v-if="t.type === 'credit'" :size="18" />
                    <ArrowUpRight v-else :size="18" />
                  </span>
                  <div class="th-info">
                    <div class="th-name">{{ getTransactionTitle(t) }}</div>
                    <div class="th-meta">
                      <span>{{ formatTimeCard(t.timestamp) }}</span>
                      <span v-if="hasRemarks(t)" class="th-remark">{{ getRemarks(t) }}</span>
                    </div>
                  </div>
                  <span :class="['th-badge', t.type === 'credit' ? 'in' : 'out']">{{ t.type === 'credit' ? 'Credit' : 'Debit' }}</span>
                  <div :class="['th-amt', t.type === 'credit' ? 'in' : 'out']">
                    {{ t.type === 'credit' ? '+' : '-' }}₹{{ fmtMoney(t.amount) }}
                  </div>
                </div>
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>

    <!-- Time Filter Modal for CSV Download -->
    <div class="modal fade" id="timeFilterModal" tabindex="-1" aria-labelledby="timeFilterModalLabel" aria-hidden="true">
      <div class="modal-dialog modal-dialog-centered">
        <div class="modal-content" :class="isDarkMode ? 'bg-dark' : ''" :style="isDarkMode ? 'background-color: #1e293b; border: 1px solid rgba(255,255,255,0.1);' : ''">
          <div class="modal-header border-bottom" :class="isDarkMode ? 'bg-dark border-secondary' : ''" :style="isDarkMode ? 'background-color: #1e293b; border-color: rgba(255,255,255,0.1) !important;' : ''">
            <h5 class="modal-title" :class="isDarkMode ? 'text-white' : ''" id="timeFilterModalLabel">Select Time Period</h5>
            <button type="button" class="btn-close" :class="isDarkMode ? 'btn-close-white' : ''" data-bs-dismiss="modal" aria-label="Close"></button>
          </div>
          <div class="modal-body" :style="isDarkMode ? 'background-color: #1e293b;' : ''">
            <p :class="isDarkMode ? 'text-white-50 mb-3' : 'text-muted mb-3'">Choose the time period for transaction data:</p>
            <div class="d-grid gap-2">
              <button 
                v-for="option in timeFilterOptions" 
                :key="option.value"
                @click="selectTimeFilter(option.value)"
                class="btn btn-outline-primary text-start"
                :class="isDarkMode ? 'border-secondary' : ''"
                :style="isDarkMode ? 'border-color: rgba(255,255,255,0.2); color: white;' : ''"
              >
                <div class="d-flex justify-content-between align-items-center">
                  <span>{{ option.label }}</span>
                  <i class="bi bi-chevron-right"></i>
                </div>
              </button>
            </div>
          </div>
        </div>
      </div>
    </div>

  </div>
</template>

<script>
import axios from "axios";
import notificationService from "@/services/notificationService";
import {
  LayoutDashboard,
  Send,
  Users,
  FileText,
  MessageSquare,
  LogOut,
  Bell,
  CreditCard,
  ArrowDownLeft,
  ArrowUpRight,
  Download,
  X,
  Wallet,
  Moon,
  Sun,
  AlertCircle,
  Loader2,
  CheckCircle,
  Search,
  FileSpreadsheet,
  ScanLine,
  PlusCircle
} from "lucide-vue-next";
import { useDarkMode } from "@/composables/useDarkMode";
import AvatarImg from "@/components/AvatarImg.vue";
import BankRequests from "@/components/BankRequests.vue";
import DashboardHero from "@/components/DashboardHero.vue";
import AddMoneyModal from "@/components/AddMoneyModal.vue";

export default {
  name: "Dashboard",
  components: {
    AvatarImg,
    BankRequests,
    DashboardHero,
    AddMoneyModal,
    LayoutDashboard,
    Send,
    Users,
    FileText,
    MessageSquare,
    LogOut,
    Bell,
    CreditCard,
    ArrowDownLeft,
    ArrowUpRight,
    Download,
    X,
    Wallet,
    Moon,
    Sun,
    AlertCircle,
    Loader2,
    CheckCircle,
    Search,
    FileSpreadsheet,
    ScanLine,
    PlusCircle
  },
  setup() {
    const { isDarkMode, toggleDarkMode } = useDarkMode()
    return {
      isDarkMode,
      toggleDarkMode,
      Moon,
      Sun
    }
  },
  data() {
    return {
      customerId: Number(localStorage.getItem("customer_id")),
      customerName: localStorage.getItem("customer_name") || "Customer",
      balance: 0,
      transactions: [],
      transactions: [],
      beneficiaries: [],
      transfer: {
        beneficiary_account: '',
        amount: '',
        remarks: ''
      },
      notifications: [],
      unreadCount: 0,
      showNotifications: false,
      currentView: 'dashboard',
      navItems: [
        { id: 'dashboard', label: 'Dashboard', path: '/dashboard', icon: LayoutDashboard },
        { id: 'beneficiary', label: 'Beneficiaries', path: '/beneficiary', icon: Users },
        { id: 'transfer', label: 'Transfer Money', path: '/transfer', icon: Send },
        { id: 'history', label: 'Transactions', path: '/history', icon: FileText },
        { id: 'payments', label: 'Payments', path: '/payments', icon: Wallet },
        { id: 'chatbot', label: 'AI Assistant', path: '/chatbot', icon: MessageSquare },
        { id: 'disputes', label: 'Disputes', path: '/disputes', icon: AlertCircle }
      ],
      spendingCategories: [],
      spendingTotal: 0,
      spendingCount: 0,
      spendingLabel: "",
      spendingPeriod: "month",
      spendingLoading: false,
      spendingPeriods: [{ key: "month", label: "This month" }, { key: "all", label: "All time" }],
      myUpi: "",
      isDownloadingCSV: false,
      downloadSuccessMessage: null,
      accountNumber: null,
      showAccountNumber: false,
      accountNumberTimer: null,
      timeFilterOptions: [
        { label: 'Last 24 Hours', value: 'last_24h' },
        { label: 'Last One Week', value: 'last_week' },
        { label: 'Last One Month', value: 'last_month' },
        { label: 'Lifetime Data', value: 'lifetime' }
      ],
      selectedTimeFilter: 'lifetime',
      isDownloadingPDF: false,
      historyPeriod: 'lifetime',
      historyType: 'all',
      historySearch: '',
      historyPeriods: [
        { label: '24 hours', value: 'last_24h' },
        { label: '7 days', value: 'last_week' },
        { label: '30 days', value: 'last_month' },
        { label: 'All time', value: 'lifetime' }
      ]
    };
  },
  computed: {
    filteredHistory() {
      const cut = { last_24h: 1, last_week: 7, last_month: 30 }[this.historyPeriod];
      const since = cut ? Date.now() - cut * 86400000 : null;
      const q = this.historySearch.trim().toLowerCase();
      return (this.transactions || []).filter((t) => {
        if (this.historyType !== 'all' && t.type !== this.historyType) return false;
        if (since && new Date(String(t.timestamp).replace(' ', 'T')).getTime() < since) return false;
        if (q && !(`${t.description || ''} ${t.amount}`.toLowerCase().includes(q))) return false;
        return true;
      });
    },
    historyStats() {
      let inn = 0, out = 0;
      this.filteredHistory.forEach((t) => { if (t.type === 'credit') inn += t.amount; else out += t.amount; });
      return { in: inn, out };
    },
    groupedHistory() {
      const groups = [];
      const today = new Date().toDateString();
      const yday = new Date(Date.now() - 86400000).toDateString();
      this.filteredHistory.forEach((t) => {
        const d = new Date(String(t.timestamp).replace(' ', 'T'));
        const key = d.toDateString();
        let label = key === today ? 'Today' : key === yday ? 'Yesterday'
          : d.toLocaleDateString('en-IN', { weekday: 'short', day: 'numeric', month: 'short', year: 'numeric' });
        let g = groups[groups.length - 1];
        if (!g || g.key !== key) { g = { key, label, items: [], in: 0, out: 0 }; groups.push(g); }
        g.items.push(t);
        if (t.type === 'credit') g.in += t.amount; else g.out += t.amount;
      });
      return groups;
    },
    currentViewTitle() {
      const titles = {
        dashboard: 'Dashboard Overview',
        transfer: 'Transfer Funds',
        history: 'Transaction History'
      };
      return titles[this.currentView] || 'Dashboard';
    },
    currentViewSubtitle() {
      const subtitles = {
        dashboard: "Here's what's happening with your account today.",
        transfer: 'Send money to your beneficiaries quickly and securely.',
        history: 'View all your past transactions and download statements.'
      };
      return subtitles[this.currentView] || '';
    },
    // activeBeneficiaryAccounts() {
    //   return this.beneficiaries
    //     .filter(b => b.status === 'Active')
    //     .map(b => b.account_number);
    // },
    activeBeneficiaryAccounts() {
        return this.beneficiaries
          .filter(b => b.status === 'Active')
          .map(b => ({
            name: b.name,
            account_number: b.account_number
          }));
      },
    totalSpending() {
      // Total of all debits in the chosen period (worked out by the backend)
      return this.spendingTotal || 0;
    },
    maskedAccountNumber() {
      if (!this.accountNumber) {
        return '**** **** **** ' + this.customerId.toString().padStart(4, '0');
      }
      const accountNumberStr = this.accountNumber.toString();
      let displayNumber;
      
      if (this.showAccountNumber) {
        displayNumber = accountNumberStr;
      } else {
        // Return asterisks equal to the number of digits in the account number
        displayNumber = '*'.repeat(accountNumberStr.length);
      }
      
      // Add space after every 5 digits
      return displayNumber.replace(/(.{5})/g, '$1 ').trim();
    },
    pieChartStyle() {
      // Handle empty categories
      if (!this.spendingCategories || this.spendingCategories.length === 0) {
        return {
          width: '172px',
          height: '172px',
          background: 'conic-gradient(#e9ecef 0% 100%)'
        };
      }
      
      const colors = this.spendingCategories.map(c => c.color);
      const percentages = this.spendingCategories.map(c => c.percentage);
      
      let gradientStops = [];
      let currentPercent = 0;
      
      for (let i = 0; i < colors.length; i++) {
        gradientStops.push(`${colors[i]} ${currentPercent}% ${currentPercent + percentages[i]}%`);
        currentPercent += percentages[i];
      }
      
      // Last slice always closes the ring (percentages are rounded)
      if (gradientStops.length) {
        gradientStops[gradientStops.length - 1] = gradientStops[gradientStops.length - 1].replace(/ [\d.]+%$/, ' 100%');
      }
      return {
        width: '172px',
        height: '172px',
        background: `conic-gradient(${gradientStops.join(', ')})`
      };
    }
  },
  methods: {
    onUpiPaid() {
      // Refresh balance and recent transactions after a Scan & Pay payment
      this.fetchBalance();
      this.fetchMiniStatement();
      this.fetchSpendingCategories();
      this.fetchNotifications();
    },
    getInitials(name) {
      return name
        .split(' ')
        .map(n => n[0])
        .join('')
        .toUpperCase()
        .slice(0, 2);
    },
    navigate(path) {
      this.$router.push(path);
    },
    updateViewFromRoute() {
      const path = this.$route.path;
      const viewMap = {
        '/dashboard': 'dashboard',
        '/transfer': 'transfer',
        '/history': 'history',
      };
      this.currentView = viewMap[path] || 'dashboard';
      
      if (this.currentView === 'history') {
        this.fetchAllTransactions();
      } else if (this.currentView === 'dashboard') {
        this.fetchMiniStatement();
        this.fetchSpendingCategories();
      }
    },
    handleLogout() {
      localStorage.clear();
      this.$router.push("/");
    },
    toggleNotifications() {
      this.showNotifications = !this.showNotifications;
    },
    // formatDate(timestamp) {
    //   if (!timestamp) return 'N/A';
    //   const date = new Date(timestamp);
    //   return date.toLocaleDateString('en-IN', { day: 'numeric', month: 'short', year: 'numeric' });
    // },
    formatDate(timestamp) {
      if (!timestamp) return 'N/A';
      const date = new Date(timestamp);
      return date.toLocaleDateString('en-IN', {
        day: 'numeric',
        month: 'short',
        year: 'numeric'
      });
    },
    async fetchBalance() {
      try {
        const res = await axios.get(
          `${process.env.VUE_APP_API_URL || ""}/customer/balance/${this.customerId}`
        );
        this.balance = res.data.balance;
        // Fetch account number from profile if not already set
        if (!this.accountNumber) {
          try {
            const profileRes = await axios.get(`${process.env.VUE_APP_API_URL || ""}/customer/profile/${this.customerId}`);
            if (profileRes.data && profileRes.data.account && profileRes.data.account.account_number) {
              this.accountNumber = profileRes.data.account.account_number;
            }
          } catch (profileErr) {
            console.error("Error fetching account number:", profileErr);
          }
        }
      } catch (err) {
        console.error("Error fetching balance:", err);
      }
    },
    async fetchMiniStatement() {
      try {
        const res = await axios.get(
          `${process.env.VUE_APP_API_URL || ""}/customer/mini-statement/${this.customerId}`
        );
        this.transactions = res.data;
      } catch (err) {
        console.error("Error fetching mini statement:", err);
      }
    },
    inr(v) {
      return "₹" + Number(v || 0).toLocaleString("en-IN", { maximumFractionDigits: 2 });
    },
    setSpendingPeriod(key) {
      this.spendingPeriod = key;
      this.fetchSpendingCategories();
    },
    async fetchMyUpi() {
      try {
        const res = await axios.get(`${process.env.VUE_APP_API_URL || ""}/customer/upi/${this.customerId}`);
        this.myUpi = res.data.upi_id || "";
      } catch (err) { this.myUpi = ""; }
    },
    async fetchSpendingCategories() {
      // Built from real debit transactions (transfers, UPI, bills, recharges, shopping...)
      const colors = ['#1d4ed8', '#c9a227', '#16a34a', '#e11d48', '#0891b2', '#7c3aed', '#f97316', '#64748b'];
      this.spendingLoading = this.spendingCategories.length === 0;
      try {
        const res = await axios.get(
          `${process.env.VUE_APP_API_URL || ""}/customer/spending-categories/${this.customerId}`,
          { params: { period: this.spendingPeriod } }
        );
        this.spendingCategories = (res.data.categories || []).map((cat, index) => ({
          name: cat.name,
          percentage: cat.percentage,
          spent_amount: cat.spent_amount,
          count: cat.count || 0,
          color: colors[index % colors.length]
        }));
        this.spendingTotal = res.data.total_spent || 0;
        this.spendingCount = res.data.count || 0;
        this.spendingLabel = res.data.period_label || "";
      } catch (err) {
        console.error("Error fetching spending categories:", err);
        this.spendingCategories = [];
        this.spendingTotal = 0;
        this.spendingCount = 0;
      } finally {
        this.spendingLoading = false;
      }
    },
    downloadCSV() {
      // Show modal to select time filter
      const modalElement = document.getElementById('timeFilterModal');
      if (modalElement) {
        // Use Bootstrap from window object (loaded via CDN)
        const Bootstrap = window.bootstrap || bootstrap;
        const modal = new Bootstrap.Modal(modalElement);
        modal.show();
      }
    },
    selectTimeFilter(filterValue) {
      this.selectedTimeFilter = filterValue;
      // Close modal
      const modalElement = document.getElementById('timeFilterModal');
      if (modalElement) {
        const Bootstrap = window.bootstrap || bootstrap;
        const modal = Bootstrap.Modal.getInstance(modalElement);
        if (modal) {
          modal.hide();
        }
      }
      // Proceed with download
      this.performCSVDownload(filterValue);
    },
    async performCSVDownload(timeFilter) {
      this.isDownloadingCSV = true;
      this.downloadSuccessMessage = null;
      
      try {
        // Generate filename based on time filter
        const filterNames = {
          'last_24h': 'last_24_hours',
          'last_week': 'last_week',
          'last_month': 'last_month',
          'lifetime': 'lifetime'
        };
        const filename = `transactions_${filterNames[timeFilter] || 'lifetime'}.csv`;
        
        const res = await axios.get(
          `${process.env.VUE_APP_API_URL || ""}/customer/transactions/${this.customerId}?format=csv&time_filter=${timeFilter}`,
          { responseType: "blob" }
        );
        const url = window.URL.createObjectURL(new Blob([res.data]));
        const link = document.createElement("a");
        link.href = url;
        link.setAttribute("download", filename);
        document.body.appendChild(link);
        link.click();
        link.remove();
        window.URL.revokeObjectURL(url);
        
        // Show success message
        const defaultDownloadPath = navigator.platform.toLowerCase().includes('win') 
          ? 'Downloads folder' 
          : navigator.platform.toLowerCase().includes('mac')
          ? 'Downloads folder'
          : 'Downloads directory';
        
        const filterLabels = {
          'last_24h': 'Last 24 Hours',
          'last_week': 'Last One Week',
          'last_month': 'Last One Month',
          'lifetime': 'Lifetime'
        };
        
        this.downloadSuccessMessage = `CSV file (${filterLabels[timeFilter]}) downloaded successfully! Check your ${defaultDownloadPath} for '${filename}'`;
        
        // Auto-hide success message after 5 seconds
        setTimeout(() => {
          this.downloadSuccessMessage = null;
        }, 5000);
      } catch (err) {
        console.error("Error downloading CSV:", err);
        alert("Failed to download CSV. Please try again.");
      } finally {
        this.isDownloadingCSV = false;
      }
    },
    async downloadPDF() {
      try {
        const res = await axios.get(
          `${process.env.VUE_APP_API_URL || ""}/customer/transactions/${this.customerId}?format=pdf`,
          { responseType: "blob" }
        );
        const url = window.URL.createObjectURL(new Blob([res.data]));
        const link = document.createElement("a");
        link.href = url;
        link.setAttribute("download", "transactions.pdf");
        document.body.appendChild(link);
        link.click();
        link.remove();
      } catch (err) {
        console.error("Error downloading PDF:", err);
      }
    },
    async fetchNotifications() {
      try {
        const data = await notificationService.getAll(this.customerId);
        this.notifications = data;
        this.unreadCount = data.filter((n) => !n.is_read).length;
      } catch (err) {
        console.error("Error fetching notifications:", err);
      }
    },
    async markAsRead(id) {
      try {
        await notificationService.markAsRead(id);
        this.fetchNotifications();
      } catch (err) {
        console.error("Error marking as read:", err);
      }
    },
    async deleteNotification(id) {
      try {
        await notificationService.delete(id);
        this.fetchNotifications();
      } catch (err) {
        console.error("Error deleting notification:", err);
      }
    },
    async fetchBeneficiaries() {
      try {
        const res = await axios.get(
          `${process.env.VUE_APP_API_URL || ""}/customer/beneficiaries/${this.customerId}`
        );
        this.beneficiaries = res.data;
      } catch (err) {
        console.error("Error fetching beneficiaries:", err);
      }
    },
    async transferFunds() {
      if (!this.transfer.beneficiary_account || !this.transfer.amount) {
        alert('Please fill in all required fields');
        return;
      }

      // Extract account number from the selected beneficiary
      const accountNumber = typeof this.transfer.beneficiary_account === 'string' 
        ? this.transfer.beneficiary_account 
        : this.transfer.beneficiary_account.account_number;

      try {
        const res = await axios.post((process.env.VUE_APP_API_URL || "") + '/customer/initiate-transfer', {
          customer_id: this.customerId,
          amount: parseFloat(this.transfer.amount),
          beneficiary_account: accountNumber,
          remarks: this.transfer.remarks
        });

        console.log("Initiate-transfer RESPONSE:", res.data);

        this.$router.push({
          name: "TransactionConfirm",
          query: {
            session_id: res.data.session_id,
            customer_id: this.customerId,
            amount: this.transfer.amount,
            beneficiary_account: accountNumber,
            remarks: this.transfer.remarks
          }
        });
      } catch (err) {
        console.error('Error initiating transfer:', err);
        alert(err.response?.data?.message || 'Error initiating transfer');
      }
    },

    fmtMoney(x) {
      return Number(x || 0).toLocaleString('en-IN', { minimumFractionDigits: 0, maximumFractionDigits: 2 });
    },
    async downloadStatementPDF() {
      this.isDownloadingPDF = true;
      this.downloadSuccessMessage = null;
      try {
        const res = await axios.get(`${process.env.VUE_APP_API_URL || ""}/customer/transactions/${this.customerId}`, {
          params: { format: 'pdf', time_filter: this.historyPeriod },
          responseType: 'blob'
        });
        const last4 = String(this.accountNumber || localStorage.getItem('account_number') || '').slice(-4);
        const stamp = new Date().toLocaleDateString('en-GB', { day: '2-digit', month: 'short', year: 'numeric' }).replace(/ /g, '');
        const filename = `GIRO_Statement_${last4 ? last4 + '_' : ''}${stamp}.pdf`;
        const url = window.URL.createObjectURL(new Blob([res.data], { type: 'application/pdf' }));
        const link = document.createElement('a');
        link.href = url;
        link.setAttribute('download', filename);
        document.body.appendChild(link);
        link.click();
        link.remove();
        window.URL.revokeObjectURL(url);
        const label = (this.historyPeriods.find((p) => p.value === this.historyPeriod) || {}).label || 'All time';
        this.downloadSuccessMessage = `Statement (${label}) downloaded as ${filename}`;
      } catch (err) {
        console.error('PDF download failed', err);
        this.downloadSuccessMessage = null;
        alert("Couldn't create the statement. Please check the backend is running.");
      } finally {
        this.isDownloadingPDF = false;
      }
    },
    async fetchAllTransactions() {
      try {
        const res = await axios.get(
          `${process.env.VUE_APP_API_URL || ""}/customer/transactions/${this.customerId}`
        );
        this.transactions = res.data;
      } catch (err) {
        console.error("Error fetching transactions:", err);
      }
    },
    
    // Helper methods for transaction card display with IST timezone conversion
    // formatDateCard(timestamp) {
    //   if (!timestamp) return 'N/A';
    //   const date = new Date(timestamp);
    //   // Convert to IST (UTC+5:30)
    //   const istDate = new Date(date.toLocaleString('en-US', { timeZone: 'Asia/Kolkata' }));
    //   const day = istDate.getDate();
    //   const month = istDate.toLocaleDateString('en-GB', { month: 'short', timeZone: 'Asia/Kolkata' });
    //   const year = istDate.getFullYear().toString().slice(-2);
    //   return `${day} ${month} ${year}`;
    // },

    formatDateCard(timestamp) {
      if (!timestamp) return 'N/A';
      const date = new Date(timestamp);
      return date.toLocaleDateString('en-GB', { 
        day: '2-digit', 
        month: 'short', 
        year: '2-digit'
      });
    },

    // formatTimeCard(timestamp) {
    //   if (!timestamp) return 'N/A';
    //   const date = new Date(timestamp);
    //   // Convert to IST (UTC+5:30)
    //   return date.toLocaleTimeString('en-GB', { 
    //     hour: '2-digit', 
    //     minute: '2-digit', 
    //     second: '2-digit', 
    //     hour12: false,
    //     timeZone: 'Asia/Kolkata'
    //   });
    // },

    formatTimeCard(timestamp) {
      if (!timestamp) return 'N/A';
      const date = new Date(timestamp);
      return date.toLocaleTimeString('en-GB', { 
        hour: '2-digit', 
        minute: '2-digit',
        hour12: false
      });
    },

    getTransactionTitle(transaction) {
      // Extract the main part before " - " (which typically contains remarks)
      const description = transaction.description || '';
      const parts = description.split(' - ');
      return parts[0].trim();
    },

    hasRemarks(transaction) {
      const description = transaction.description || '';
      const parts = description.split(' - ');
      // Check if there's a second part and it's not empty
      return parts.length > 1 && parts[1] && parts[1].trim() !== '';
    },

    getRemarks(transaction) {
      const description = transaction.description || '';
      const parts = description.split(' - ');
      // Return everything after the first " - "
      if (parts.length > 1) {
        return parts.slice(1).join(' - ').trim();
      }
      return '';
    },
    revealAccountNumber() {
      // Only reveal if account number is available
      if (!this.accountNumber) return;
      
      // Clear any existing timer
      if (this.accountNumberTimer) {
        clearTimeout(this.accountNumberTimer);
        this.accountNumberTimer = null;
      }
      
      // Show the account number
      this.showAccountNumber = true;
      
      // Set timer to hide after 3 seconds
      this.accountNumberTimer = setTimeout(() => {
        this.showAccountNumber = false;
        this.accountNumberTimer = null;
      }, 3000);
    },
    hideAccountNumber() {
      // Clear the timer if user moves mouse away before 3 seconds
      if (this.accountNumberTimer) {
        clearTimeout(this.accountNumberTimer);
        this.accountNumberTimer = null;
      }
      // Hide the account number immediately when mouse leaves
      this.showAccountNumber = false;
    },
  },
  mounted() {
    this.fetchMyUpi();
    this.updateViewFromRoute();
    this.fetchBalance();
    this.fetchMiniStatement();
    this.fetchSpendingCategories();
    this.fetchBeneficiaries();
    this.fetchNotifications();
  },
  beforeUnmount() {
    // Clean up timer when component is destroyed
    if (this.accountNumberTimer) {
      clearTimeout(this.accountNumberTimer);
      this.accountNumberTimer = null;
    }
    
    // Close notifications when clicking outside
    document.addEventListener('click', (e) => {
      if (this.showNotifications && !e.target.closest('.notification-dropdown') && !e.target.closest('.btn')) {
        this.showNotifications = false;
      }
    });
  },
  beforeUnmount() {
    // Clean up timer when component is destroyed
    if (this.accountNumberTimer) {
      clearTimeout(this.accountNumberTimer);
      this.accountNumberTimer = null;
    }
  },
  watch: {
    '$route': 'updateViewFromRoute'
  }
};
</script>

<style scoped>
/* Scan & Pay quick action stands out in GIRO navy + gold */
.qa-add-ico { background: #fdf3d7; color: #a8861a; box-shadow: 0 0 0 3px rgba(201, 162, 39, .18); }
.qa-scan-ico { background: linear-gradient(135deg, #0b1f3a, #1a3561); color: #fff; box-shadow: 0 0 0 3px rgba(201, 162, 39, .35); }
/* ---------- Transaction history ---------- */
.th-wrap { display: flex; flex-direction: column; gap: 18px; }
.th-head { display: flex; justify-content: space-between; align-items: flex-end; gap: 16px; flex-wrap: wrap; }
.th-title { margin: 0; font-weight: 800; color: #0b1f3a; font-size: 1.25rem; }
.th-sub { margin: 4px 0 0; color: #64748b; font-size: .9rem; }
.th-actions { display: flex; gap: 10px; flex-wrap: wrap; }
.th-btn { display: inline-flex; align-items: center; gap: 8px; border-radius: 12px; padding: 10px 16px; font-weight: 700; font-size: .88rem; border: 1px solid transparent; transition: transform .15s, box-shadow .15s, background .15s; }
.th-btn:disabled { opacity: .6; }
.th-btn-primary { background: linear-gradient(135deg, #0b1f3a, #13294b); color: #fff; box-shadow: 0 10px 22px rgba(11, 31, 58, .22); border-bottom: 2px solid #c9a227; }
.th-btn-primary:hover:not(:disabled) { transform: translateY(-1px); box-shadow: 0 14px 26px rgba(11, 31, 58, .28); }
.th-btn-ghost { background: #fff; color: #0b1f3a; border-color: #d6e2f3; }
.th-btn-ghost:hover:not(:disabled) { border-color: #1ea7ff; color: #0a5cff; }
.th-toast { display: flex; align-items: center; gap: 10px; background: #ecfdf5; border: 1px solid #a7f3d0; color: #065f46; border-radius: 12px; padding: 10px 14px; font-size: .88rem; font-weight: 600; }
.th-toast span { flex: 1; }
.th-toast button { border: 0; background: transparent; color: inherit; }
.th-stats { display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 14px; }
.th-stat { display: flex; align-items: center; gap: 12px; background: #fff; border: 1px solid #e1eaf6; border-radius: 16px; padding: 14px 16px; box-shadow: 0 6px 18px rgba(11, 31, 58, .04); }
.th-stat small { display: block; color: #64748b; font-size: .72rem; font-weight: 700; text-transform: uppercase; letter-spacing: .05em; }
.th-stat b { font-size: 1.15rem; color: #0b1f3a; }
.th-stat-ico { width: 40px; height: 40px; border-radius: 12px; display: grid; place-items: center; flex-shrink: 0; }
.th-stat.in .th-stat-ico { background: #dcfce7; color: #047857; }
.th-stat.out .th-stat-ico { background: #ffe4e6; color: #be123c; }
.th-stat.net .th-stat-ico { background: #e0edff; color: #0a5cff; }
.th-stat.count .th-stat-ico { background: #fef3c7; color: #b45309; }
.th-stat b.pos { color: #047857; }
.th-stat b.neg { color: #be123c; }
.th-panel { background: #fff; border: 1px solid #e1eaf6; border-radius: 18px; box-shadow: 0 10px 26px rgba(11, 31, 58, .05); overflow: hidden; }
.th-toolbar { display: flex; gap: 12px; align-items: center; flex-wrap: wrap; padding: 14px 18px; border-bottom: 1px solid #edf2fa; background: #f8fbff; }
.th-seg { display: inline-flex; background: #eef3fb; border-radius: 12px; padding: 3px; gap: 2px; }
.th-seg button { border: 0; background: transparent; color: #475569; font-weight: 700; font-size: .8rem; padding: 7px 12px; border-radius: 9px; white-space: nowrap; }
.th-seg button.on { background: #fff; color: #0a5cff; box-shadow: 0 2px 6px rgba(11, 31, 58, .08); }
.th-search { margin-left: auto; display: flex; align-items: center; gap: 8px; background: #fff; border: 1px solid #d6e2f3; border-radius: 12px; padding: 7px 12px; color: #94a3b8; min-width: 220px; }
.th-search input { border: 0; outline: 0; background: transparent; width: 100%; font-size: .88rem; color: #0b1f3a; }
.th-group + .th-group { border-top: 1px solid #edf2fa; }
.th-day { display: flex; justify-content: space-between; padding: 10px 18px; background: #fbfcfe; color: #64748b; font-size: .76rem; font-weight: 800; text-transform: uppercase; letter-spacing: .05em; }
.th-day-sum { text-transform: none; letter-spacing: 0; font-weight: 700; color: #94a3b8; }
.th-row { display: flex; align-items: center; gap: 14px; padding: 13px 18px; border-top: 1px solid #f1f5fb; transition: background .15s; }
.th-row:hover { background: #f6f9ff; }
.th-ico { width: 40px; height: 40px; border-radius: 12px; display: grid; place-items: center; flex-shrink: 0; }
.th-ico.in { background: #dcfce7; color: #047857; }
.th-ico.out { background: #ffe4e6; color: #be123c; }
.th-info { flex: 1; min-width: 0; }
.th-name { font-weight: 700; color: #0b1f3a; font-size: .94rem; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.th-meta { display: flex; gap: 10px; color: #94a3b8; font-size: .78rem; margin-top: 2px; min-width: 0; }
.th-remark { white-space: nowrap; overflow: hidden; text-overflow: ellipsis; color: #64748b; }
.th-badge { font-size: .68rem; font-weight: 800; text-transform: uppercase; letter-spacing: .05em; padding: 3px 8px; border-radius: 999px; }
.th-badge.in { background: #dcfce7; color: #047857; }
.th-badge.out { background: #ffe4e6; color: #be123c; }
.th-amt { min-width: 110px; text-align: right; font-weight: 800; font-size: 1rem; }
.th-amt.in { color: #047857; }
.th-amt.out { color: #0b1f3a; }
.th-empty { text-align: center; padding: 50px 20px; color: #64748b; }
.th-empty-ico { width: 56px; height: 56px; border-radius: 16px; background: #eef5ff; color: #0a5cff; display: grid; place-items: center; margin: 0 auto 12px; }
.th-empty h6 { font-weight: 800; color: #0b1f3a; }
@media (max-width: 991.98px) { .th-stats { grid-template-columns: repeat(2, minmax(0, 1fr)); } }
@media (max-width: 575.98px) {
  .th-search { margin-left: 0; width: 100%; }
  .th-badge { display: none; }
  .th-amt { min-width: 0; font-size: .92rem; }
  .th-actions, .th-btn { width: 100%; justify-content: center; }
}
:global([data-theme="dark"]) .th-title, :global([data-theme="dark"]) .th-name, :global([data-theme="dark"]) .th-stat b { color: #f1f5f9; }
:global([data-theme="dark"]) .th-stat, :global([data-theme="dark"]) .th-panel { background: #1e293b; border-color: rgba(255,255,255,.1); }
:global([data-theme="dark"]) .th-toolbar, :global([data-theme="dark"]) .th-day { background: #172236; border-color: rgba(255,255,255,.08); }
:global([data-theme="dark"]) .th-row { border-color: rgba(255,255,255,.06); }
:global([data-theme="dark"]) .th-row:hover { background: #22324d; }
:global([data-theme="dark"]) .th-seg { background: #0f172a; }
:global([data-theme="dark"]) .th-seg button.on { background: #1e293b; color: #7cc4ff; }
:global([data-theme="dark"]) .th-search { background: #0f172a; border-color: rgba(255,255,255,.12); }
:global([data-theme="dark"]) .th-search input { color: #f1f5f9; }
:global([data-theme="dark"]) .th-amt.out { color: #f1f5f9; }
:global([data-theme="dark"]) .th-btn-ghost { background: #1e293b; color: #f1f5f9; border-color: rgba(255,255,255,.15); }

/* Custom styles for premium look */
.font-sans {
  font-family: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Oxygen, Ubuntu, Cantarell, 'Open Sans', 'Helvetica Neue', sans-serif;
}

.logo-box {
  width: 48px;
  height: 48px;
}

.avatar {
  width: 40px;
  height: 40px;
  font-size: 14px;
}

.btn-ghost-dark {
  background: transparent;
  border: none;
  color: rgba(255, 255, 255, 0.5);
  transition: all 0.2s ease;
}

.btn-ghost-dark:hover {
  background: rgba(255, 255, 255, 0.1);
  color: white;
}

.hover-text-white:hover {
  color: white !important;
}

.hover-bg-danger-subtle:hover {
  background-color: rgba(220, 53, 69, 0.1);
}

.transition-all {
  transition: all 0.2s ease;
}

.credit-card {
  min-height: 200px;
}

/* Keep the page comfortable on very wide screens */
.dash-content { max-width: 1800px; margin: 0 auto; width: 100%; }
@media (min-width: 992px) {
  .dash-side { position: sticky; top: 24px; }
}

/* Spending summary */
.sp-toggle { display: inline-flex; background: #eef2f9; border-radius: 999px; padding: 3px; flex-shrink: 0; }
.sp-toggle button { border: 0; background: transparent; font-size: .74rem; font-weight: 700; color: #64748b; padding: 5px 10px; border-radius: 999px; white-space: nowrap; }
.sp-toggle button.on { background: #fff; color: #0b1f3a; box-shadow: 0 1px 4px rgba(15, 23, 42, .12); }
.sp-empty { display: flex; flex-direction: column; align-items: center; gap: 8px; color: #94a3b8; padding: 36px 0; text-align: center; }
.sp-chart-row { display: flex; align-items: center; gap: 22px; margin: 6px 0 18px; }
.sp-hole { position: absolute; inset: 24px; border-radius: 50%; display: flex; flex-direction: column; align-items: center; justify-content: center; box-shadow: 0 2px 10px rgba(15, 23, 42, .08); }
.sp-total { font-size: 1.15rem; }
.sp-top { display: flex; flex-direction: column; min-width: 0; }
.sp-top b { font-size: 1.1rem; }
.sp-top-amt { font-weight: 800; font-size: 1.25rem; }
.sp-list { display: flex; flex-direction: column; gap: 12px; }
.sp-row { font-size: .9rem; }
.sp-dot { width: 10px; height: 10px; border-radius: 50%; display: inline-block; }
.sp-bar { height: 6px; background: #eef2f7; border-radius: 99px; overflow: hidden; }
.sp-bar span { display: block; height: 100%; border-radius: 99px; }
@media (max-width: 420px) { .sp-chart-row { flex-direction: column; } }

/* Receive money card */
.rc-card { background: linear-gradient(135deg, #0b1f3a, #1a3561) !important; color: #fff; border-bottom: 3px solid #c9a227 !important; }
.rc-ico { width: 46px; height: 46px; border-radius: 14px; background: rgba(201, 162, 39, .18); color: #e3c35a; display: flex; align-items: center; justify-content: center; flex-shrink: 0; }
.rc-kicker { color: #e3c35a; font-weight: 700; font-size: .72rem; text-transform: uppercase; letter-spacing: .08em; }
.rc-upi { font-family: ui-monospace, Menlo, Consolas, monospace; font-weight: 700; font-size: 1.02rem; }
.rc-sub { color: rgba(255, 255, 255, .6); font-size: .76rem; display: block; }
.rc-btn { background: #c9a227; color: #0b1f3a; font-weight: 800; border-radius: 12px; padding: 8px 14px; white-space: nowrap; }
.rc-btn:hover { background: #e3c35a; color: #0b1f3a; }
.min-w-0 { min-width: 0; }

.glass-icon {
  background: rgba(255, 255, 255, 0.2);
  backdrop-filter: blur(10px);
}

.btn-white {
  background: white;
}

.hover-lift {
  transition: transform 0.2s ease, box-shadow 0.2s ease;
}

.hover-lift:hover {
  transform: translateY(-4px);
  box-shadow: 0 8px 16px rgba(0, 0, 0, 0.1) !important;
}

.hover-bg-light {
  transition: background-color 0.2s ease;
}

.hover-bg-light:hover {
  background-color: #f8f9fa;
}

.cursor-pointer {
  cursor: pointer;
}

.notification-dropdown {
  animation: slideDown 0.2s ease;
}

@keyframes slideDown {
  from {
    opacity: 0;
    transform: translateY(-10px);
  }
  to {
    opacity: 1;
    transform: translateY(0);
  }
}

.modal-backdrop {
  background-color: rgba(0, 0, 0, 0.5);
}

.gap-1 {
  gap: 0.25rem;
}

.gap-2 {
  gap: 0.5rem;
}

.gap-3 {
  gap: 1rem;
}

.py-2\.5 {
  padding-top: 0.625rem;
  padding-bottom: 0.625rem;
}

.z-1 {
  z-index: 1;
}

/* Bootstrap 5 subtle backgrounds */
.bg-primary-subtle {
  background-color: rgba(13, 110, 253, 0.1);
}

.bg-success-subtle {
  background-color: rgba(25, 135, 84, 0.1);
}

.bg-warning-subtle {
  background-color: rgba(255, 193, 7, 0.1);
}

.bg-info-subtle {
  background-color: rgba(13, 202, 240, 0.1);
}

.text-primary {
  color: #0d6efd !important;
}

.text-success {
  color: #198754 !important;
}

.text-warning {
  color: #ffc107 !important;
}

.text-info {
  color: #0dcaf0 !important;
}

.logout-btn {
  background: #fff;
  border: 1px solid rgba(220, 53, 69, 0.35);
  color: #dc3545;
  border-radius: 12px;
  transition: all 0.25s ease-in-out;
  box-shadow: 0 2px 6px rgba(255, 0, 0, 0.06);
}

.logout-btn:hover {
  background: rgba(220, 53, 69, 0.08);
  border-color: rgba(220, 53, 69, 0.7);
  box-shadow: 0 4px 10px rgba(220, 53, 69, 0.15);
  transform: translateY(-2px);
}

.logout-btn:active {
  transform: scale(0.98);
  background: rgba(220, 53, 69, 0.16);
}

/* Transaction Card Styles */
.transaction-card {
  transition: all 0.3s ease;
  cursor: default;
}

.transaction-card:hover {
  transform: translateY(-2px);
  box-shadow: 0 8px 20px rgba(0, 0, 0, 0.12) !important;
}

.bg-success-light {
  background: linear-gradient(135deg, rgba(25, 135, 84, 0.08) 0%, rgba(25, 135, 84, 0.04) 100%);
  border-left: 4px solid #198754 !important;
}

.bg-danger-light {
  background: linear-gradient(135deg, rgba(220, 53, 69, 0.08) 0%, rgba(220, 53, 69, 0.04) 100%);
  border-left: 4px solid #dc3545 !important;
}

.transaction-icon {
  flex-shrink: 0;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.15);
}

.sidebar {
  flex-shrink: 0;
}

.cursor-pointer {
  cursor: pointer;
}

.hover-bg-light-transition {
  transition: background-color 0.2s ease;
}

.hover-bg-light-transition:hover {
  background-color: rgba(255,255,255,0.1) !important;
}

.modal-backdrop {
  animation: fadeIn 0.2s ease;
}

@keyframes fadeIn {
  from {
    opacity: 0;
  }
  to {
    opacity: 1;
  }
}

/* Spinner animation for CSV download */
.spinner {
  animation: spin 1s linear infinite;
}

@keyframes spin {
  from {
    transform: rotate(0deg);
  }
  to {
    transform: rotate(360deg);
  }
}
</style>

